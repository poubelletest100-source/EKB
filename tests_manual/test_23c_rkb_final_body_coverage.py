from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import json
import re

import pandas as pd


# =============================================================================
# PATHS
# =============================================================================

ROOT = Path(__file__).resolve().parents[1]

BODY_INPUT = (
    ROOT
    / "tests_manual"
    / "test_23a"
    / "natural_act_mentions.csv"
)

RTS_XLSX = (
    ROOT
    / "data"
    / "RTS_links.xlsx"
)

DATA_INPUT = (
    ROOT
    / "data"
    / "input"
)

OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_23c"
)

OUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

LEDGER_CSV = (
    OUT_DIR
    / "body_target_final_coverage.csv"
)

PHYSICAL_CSV = (
    OUT_DIR
    / "physical_corpus_inventory.csv"
)

SUMMARY_JSON = (
    OUT_DIR
    / "summary.json"
)


ROOT_CELEX = "32013R0575"


print("=" * 120)
print("TEST 23c - COUVERTURE FINALE DES ACTES CITES PAR LE CRR")
print("=" * 120)


# =============================================================================
# 1. INPUT CHECKS
# =============================================================================

for path in [
    BODY_INPUT,
    RTS_XLSX,
]:

    if not path.exists():

        raise FileNotFoundError(
            path
        )


if not DATA_INPUT.exists():

    raise FileNotFoundError(
        DATA_INPUT
    )


body = pd.read_csv(
    BODY_INPUT,
    dtype=str,
).fillna("")


rts = pd.read_excel(
    RTS_XLSX,
    engine="openpyxl",
    dtype=str,
).fillna("")


print()
print(
    "Body mention rows :",
    len(
        body
    ),
)

print(
    "RTS rows :",
    len(
        rts
    ),
)

print(
    "data/input :",
    DATA_INPUT,
)


# =============================================================================
# 2. NATURAL ACT -> CELEX
# =============================================================================

TYPE_TO_CODE = {
    "Regulation": "R",
    "Directive": "L",
    "Decision": "D",
}


def modern_celex(
    act_type,
    year,
    number,
):

    code = TYPE_TO_CODE.get(
        str(
            act_type
        )
    )

    if not code:

        return ""


    try:

        year = int(
            float(
                year
            )
        )

        number = int(
            float(
                number
            )
        )

    except Exception:

        return ""


    return (
        f"3{year:04d}"
        f"{code}"
        f"{number:04d}"
    )


LEGACY_RE = re.compile(
    r"""
    ^
    (?P<type>
        Regulation
        |
        Directive
        |
        Decision
    )
    \|LEGACY\|
    (?P<yy>\d{2})
    /
    (?P<number>\d+)
    /
    (?P<suffix>[A-Z]+)
    $
    """,
    re.I | re.X,
)


def legacy_celex(
    identity,
):

    match = LEGACY_RE.fullmatch(
        str(
            identity
        )
    )


    if not match:

        return ""


    act_type = (
        match.group(
            "type"
        ).capitalize()
    )


    code = TYPE_TO_CODE.get(
        act_type
    )


    if not code:

        return ""


    yy = int(
        match.group(
            "yy"
        )
    )


    # The legacy references observed in this CRR are twentieth-century acts.
    year = 1900 + yy


    number = int(
        match.group(
            "number"
        )
    )


    return (
        f"3{year:04d}"
        f"{code}"
        f"{number:04d}"
    )


def body_row_celex(
    row,
):

    legacy = (
        str(
            row.get(
                "legacy",
                ""
            )
        )
        .strip()
        .lower()
        == "true"
    )


    if legacy:

        return legacy_celex(
            row.get(
                "identity",
                ""
            )
        )


    return modern_celex(
        row.get(
            "act_type",
            ""
        ),
        row.get(
            "year",
            ""
        ),
        row.get(
            "number",
            ""
        ),
    )


body[
    "target_celex"
] = body.apply(
    body_row_celex,
    axis=1,
)


unresolved_body_rows = body[
    body[
        "target_celex"
    ]
    == ""
].copy()


body_external = body[
    (
        body[
            "target_celex"
        ]
        != ""
    )
    &
    (
        body[
            "target_celex"
        ]
        != ROOT_CELEX
    )
].copy()


body_target_set = {
    value
    for value
    in body_external[
        "target_celex"
    ]
    if value
}


print()
print("=" * 120)
print("1. BODY EXTERNAL TARGETS")
print("=" * 120)

print(
    "Occurrences :",
    len(
        body_external
    ),
)

print(
    "Distinct CELEX :",
    len(
        body_target_set
    ),
)

print(
    "Unresolved natural rows :",
    len(
        unresolved_body_rows
    ),
)


if len(
    unresolved_body_rows
):

    print()
    print(
        "WARNING - unresolved natural references :"
    )

    print(
        unresolved_body_rows[
            [
                "source_article",
                "matched_text",
                "identity",
            ]
        ]
        .head(
            30
        )
        .to_string(
            index=False
        )
    )


# =============================================================================
# 3. GLOBAL STAGE2 WORKLIST
# =============================================================================

def normalize_celex(
    value,
):

    value = str(
        value
        or ""
    ).strip().upper()


    value = re.sub(
        r"\.0$",
        "",
        value,
    )


    return value


required_rts_columns = [
    "CELEX",
    "Related_to_CELEX",
]


missing_rts_columns = [
    column
    for column
    in required_rts_columns
    if column not in rts.columns
]


if missing_rts_columns:

    raise RuntimeError(
        "Colonnes RTS manquantes : "
        + ", ".join(
            missing_rts_columns
        )
    )


rts[
    "_root"
] = rts[
    "CELEX"
].map(
    normalize_celex
)


rts[
    "_related"
] = rts[
    "Related_to_CELEX"
].map(
    normalize_celex
)


root_set = {
    value
    for value
    in rts[
        "_root"
    ]
    if value
}


related_set = {
    value
    for value
    in rts[
        "_related"
    ]
    if value
}


worklist_set = (
    root_set
    | related_set
)


parents_by_related = defaultdict(
    set
)


# Important:
# do NOT use itertuples() with columns named "_root" / "_related".
# Pandas can rename fields beginning with "_".
for root_value, related_value in zip(
    rts[
        "_root"
    ],
    rts[
        "_related"
    ],
):

    root_value = normalize_celex(
        root_value
    )

    related_value = normalize_celex(
        related_value
    )


    if (
        root_value
        and related_value
    ):

        parents_by_related[
            related_value
        ].add(
            root_value
        )


print()
print("=" * 120)
print("2. GLOBAL STAGE2 WORKLIST")
print("=" * 120)

print(
    "Roots distinct :",
    len(
        root_set
    ),
)

print(
    "Related distinct :",
    len(
        related_set
    ),
)

print(
    "Global worklist union :",
    len(
        worklist_set
    ),
)


# =============================================================================
# 4. PHYSICAL FOLDER IDENTITY
# =============================================================================

# Supported examples:
#
# 32013R0575
# 02013R0575-20260626
# 32013L0036
# 02013L0036-20260101
#
# A consolidated CELEX folder beginning with 0 is mapped back to
# the basic-act CELEX beginning with 3 for coverage comparison.

FOLDER_RE = re.compile(
    r"""
    ^
    (?P<prefix>[03])
    (?P<year>\d{4})
    (?P<code>[A-Z])
    (?P<number>\d+)
    (?:
        -
        (?P<date>\d{8})
    )?
    $
    """,
    re.I | re.X,
)


def base_celex_from_folder(
    name,
):

    match = FOLDER_RE.fullmatch(
        str(
            name
        ).strip().upper()
    )


    if not match:

        return ""


    return (
        "3"
        + match.group(
            "year"
        )
        + match.group(
            "code"
        ).upper()
        + f"{int(match.group('number')):04d}"
    )


def read_json_list(
    path,
):

    try:

        payload = json.loads(
            path.read_text(
                encoding="utf-8"
            )
        )

    except Exception:

        return None


    if not isinstance(
        payload,
        list,
    ):

        return None


    return payload


def metadata_celex_values(
    payload,
):

    values = set()


    if not isinstance(
        payload,
        list,
    ):

        return values


    for item in payload:

        if not isinstance(
            item,
            dict,
        ):

            continue


        metadata = item.get(
            "metadata",
            {}
        )


        if not isinstance(
            metadata,
            dict,
        ):

            continue


        value = normalize_celex(
            metadata.get(
                "celex",
                ""
            )
        )


        if not value:

            continue


        # Metadata can contain consolidated 0... CELEX identifiers.
        # Convert them to the corresponding basic act 3... when possible.

        folder_style = base_celex_from_folder(
            value
        )


        if folder_style:

            values.add(
                folder_style
            )

        else:

            values.add(
                value
            )


    return values


physical_rows = []

physical_by_celex = defaultdict(
    list
)


all_input_folders = sorted(
    (
        path
        for path
        in DATA_INPUT.iterdir()
        if path.is_dir()
    ),
    key=lambda path:
        path.name,
)


for folder in all_input_folders:

    folder_celex = (
        base_celex_from_folder(
            folder.name
        )
    )


    xml_dir = (
        folder
        / "xml"
    )

    pdf_dir = (
        folder
        / "pdf"
    )

    html_dir = (
        folder
        / "html"
    )

    json_dir = (
        folder
        / "json"
    )


    xml_files = (
        [
            path
            for path
            in xml_dir.iterdir()
            if path.is_file()
        ]
        if xml_dir.is_dir()
        else []
    )


    pdf_files = (
        [
            path
            for path
            in pdf_dir.iterdir()
            if path.is_file()
        ]
        if pdf_dir.is_dir()
        else []
    )


    html_files = (
        [
            path
            for path
            in html_dir.iterdir()
            if path.is_file()
        ]
        if html_dir.is_dir()
        else []
    )


    stage3_files = []
    stage4_files = []

    stage3_objects = 0
    stage4_chunks = 0

    metadata_celexes = set()


    if json_dir.is_dir():

        for json_file in sorted(
            json_dir.glob(
                "*.json"
            )
        ):

            payload = read_json_list(
                json_file
            )


            if payload is None:

                continue


            metadata_celexes.update(
                metadata_celex_values(
                    payload
                )
            )


            if (
                json_file.name.lower()
                .endswith(
                    "_chunked.json"
                )
            ):

                stage4_files.append(
                    json_file
                )

                stage4_chunks += len(
                    payload
                )


            else:

                stage3_files.append(
                    json_file
                )

                stage3_objects += len(
                    payload
                )


    resolved_celexes = set(
        metadata_celexes
    )


    if folder_celex:

        resolved_celexes.add(
            folder_celex
        )


    row = {
        "folder":
            folder.name,

        "folder_base_celex":
            folder_celex,

        "metadata_celexes":
            "|".join(
                sorted(
                    metadata_celexes
                )
            ),

        "resolved_celexes":
            "|".join(
                sorted(
                    resolved_celexes
                )
            ),

        "xml_files":
            len(
                xml_files
            ),

        "pdf_files":
            len(
                pdf_files
            ),

        "html_files":
            len(
                html_files
            ),

        "stage3_json_files":
            len(
                stage3_files
            ),

        "stage3_objects":
            stage3_objects,

        "stage4_json_files":
            len(
                stage4_files
            ),

        "stage4_chunks":
            stage4_chunks,
    }


    physical_rows.append(
        row
    )


    for celex in resolved_celexes:

        physical_by_celex[
            celex
        ].append(
            row
        )


physical_df = pd.DataFrame(
    physical_rows
)


physical_df.to_csv(
    PHYSICAL_CSV,
    index=False,
    encoding="utf-8-sig",
)


print()
print("=" * 120)
print("3. PHYSICAL CORPUS")
print("=" * 120)

print(
    "Folders :",
    len(
        physical_rows
    ),
)

print(
    "Distinct CELEX identities resolved :",
    len(
        physical_by_celex
    ),
)

print(
    "Total Stage3 objects :",
    sum(
        int(
            row[
                "stage3_objects"
            ]
        )
        for row
        in physical_rows
    ),
)

print(
    "Total Stage4 chunks :",
    sum(
        int(
            row[
                "stage4_chunks"
            ]
        )
        for row
        in physical_rows
    ),
)


# =============================================================================
# 5. FINAL BODY TARGET LEDGER
# =============================================================================

ledger_rows = []


for celex in sorted(
    body_target_set
):

    body_rows = body_external[
        body_external[
            "target_celex"
        ]
        == celex
    ]


    physical_matches = (
        physical_by_celex.get(
            celex,
            []
        )
    )


    stage3_objects = sum(
        int(
            row[
                "stage3_objects"
            ]
        )
        for row
        in physical_matches
    )


    stage4_chunks = sum(
        int(
            row[
                "stage4_chunks"
            ]
        )
        for row
        in physical_matches
    )


    has_manifestation = any(
        (
            int(
                row[
                    "xml_files"
                ]
            )
            +
            int(
                row[
                    "pdf_files"
                ]
            )
            +
            int(
                row[
                    "html_files"
                ]
            )
        )
        > 0

        for row
        in physical_matches
    )


    in_roots = (
        celex
        in root_set
    )


    in_related = (
        celex
        in related_set
    )


    in_worklist = (
        celex
        in worklist_set
    )


    physical = bool(
        physical_matches
    )


    parsed = (
        stage3_objects
        > 0
    )


    chunked = (
        stage4_chunks
        > 0
    )


    if chunked:

        final_status = (
            "CHUNKED"
        )


    elif parsed:

        final_status = (
            "PARSED_NOT_CHUNKED"
        )


    elif physical:

        final_status = (
            "PHYSICAL_NOT_PARSED"
        )


    elif in_worklist:

        final_status = (
            "DISCOVERED_NOT_ACQUIRED"
        )


    else:

        final_status = (
            "NOT_DISCOVERED"
        )


    related_from_roots = (
        parents_by_related.get(
            celex,
            set()
        )
    )


    ledger_rows.append(
        {
            "target_celex":
                celex,

            "body_occurrences":
                len(
                    body_rows
                ),

            "body_source_articles":
                body_rows[
                    "source_article"
                ].nunique(),

            "body_example":
                body_rows.iloc[0][
                    "matched_text"
                ],

            "stage2_as_root":
                in_roots,

            "stage2_as_related_any_root":
                in_related,

            "stage2_worklist":
                in_worklist,

            "related_from_roots":
                "|".join(
                    sorted(
                        related_from_roots
                    )
                ),

            "physical_folder":
                physical,

            "physical_folder_names":
                "|".join(
                    row[
                        "folder"
                    ]
                    for row
                    in physical_matches
                ),

            "has_manifestation":
                has_manifestation,

            "stage3_objects":
                stage3_objects,

            "stage3_nonempty":
                parsed,

            "stage4_chunks":
                stage4_chunks,

            "stage4_nonempty":
                chunked,

            "final_status":
                final_status,
        }
    )


ledger = pd.DataFrame(
    ledger_rows
)


ledger.to_csv(
    LEDGER_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 6. METRICS
# =============================================================================

status_counts = (
    ledger[
        "final_status"
    ]
    .value_counts()
    .to_dict()
)


worklist_targets = int(
    ledger[
        "stage2_worklist"
    ]
    .astype(bool)
    .sum()
)


physical_targets = int(
    ledger[
        "physical_folder"
    ]
    .astype(bool)
    .sum()
)


parsed_targets = int(
    ledger[
        "stage3_nonempty"
    ]
    .astype(bool)
    .sum()
)


chunked_targets = int(
    ledger[
        "stage4_nonempty"
    ]
    .astype(bool)
    .sum()
)


root_targets = int(
    ledger[
        "stage2_as_root"
    ]
    .astype(bool)
    .sum()
)


related_targets = int(
    ledger[
        "stage2_as_related_any_root"
    ]
    .astype(bool)
    .sum()
)


total_targets = len(
    ledger
)


def pct(
    value,
    total,
):

    return (
        100.0
        * value
        / total
        if total
        else 0.0
    )


# =============================================================================
# 7. OCCURRENCE-WEIGHTED FINAL COVERAGE
# =============================================================================

chunked_target_set = set(
    ledger.loc[
        ledger[
            "stage4_nonempty"
        ].astype(
            bool
        ),
        "target_celex",
    ]
)


body_external[
    "present_in_final_chunks"
] = (
    body_external[
        "target_celex"
    ].isin(
        chunked_target_set
    )
)


covered_occurrences = int(
    body_external[
        "present_in_final_chunks"
    ]
    .astype(bool)
    .sum()
)


print()
print("=" * 120)
print("4. BODY TARGET FINAL COVERAGE")
print("=" * 120)

print(
    "Body targets :",
    total_targets,
)

print(
    "In global Stage2 worklist :",
    worklist_targets,
    f"({pct(worklist_targets, total_targets):.2f}%)",
)

print(
    "  as root :",
    root_targets,
)

print(
    "  as related from any root :",
    related_targets,
)

print(
    "Physical folder :",
    physical_targets,
    f"({pct(physical_targets, total_targets):.2f}%)",
)

print(
    "Stage3 nonempty :",
    parsed_targets,
    f"({pct(parsed_targets, total_targets):.2f}%)",
)

print(
    "Stage4 nonempty :",
    chunked_targets,
    f"({pct(chunked_targets, total_targets):.2f}%)",
)

print(
    "Final status counts :",
    status_counts,
)


print()
print(
    "Body occurrences represented by a chunked target :",
    covered_occurrences,
    "/",
    len(
        body_external
    ),
    f"({pct(covered_occurrences, len(body_external)):.2f}%)",
)


# =============================================================================
# 8. TARGETS NOT PRESENT IN FINAL CHUNKS
# =============================================================================

print()
print("=" * 120)
print("5. TARGETS NOT PRESENT IN FINAL CHUNKS")
print("=" * 120)


missing_final = ledger[
    ~ledger[
        "stage4_nonempty"
    ].astype(
        bool
    )
].copy()


for row in missing_final.itertuples(
    index=False
):

    print(
        " ",
        row.target_celex,
        "| body_occ=",
        row.body_occurrences,
        "| status=",
        row.final_status,
        "| root=",
        row.stage2_as_root,
        "| related=",
        row.stage2_as_related_any_root,
    )


# =============================================================================
# 9. TARGETS PRESENT IN FINAL CHUNKS
# =============================================================================

print()
print("=" * 120)
print("6. TARGETS PRESENT IN FINAL CHUNKS")
print("=" * 120)


present_final = ledger[
    ledger[
        "stage4_nonempty"
    ].astype(
        bool
    )
].copy()


for row in present_final.itertuples(
    index=False
):

    print(
        " ",
        row.target_celex,
        "| body_occ=",
        row.body_occurrences,
        "| chunks=",
        row.stage4_chunks,
        "| folders=",
        row.physical_folder_names,
    )


# =============================================================================
# 10. TOP MISSING REFERENCES BY OCCURRENCE COUNT
# =============================================================================

print()
print("=" * 120)
print("7. TOP MISSING BODY TARGETS BY OCCURRENCE COUNT")
print("=" * 120)


top_missing = (
    missing_final
    .sort_values(
        by=[
            "body_occurrences",
            "target_celex",
        ],
        ascending=[
            False,
            True,
        ],
    )
)


for row in top_missing.head(
    30
).itertuples(
    index=False
):

    print(
        " ",
        row.target_celex,
        "| body_occ=",
        row.body_occurrences,
        "| source_articles=",
        row.body_source_articles,
        "| status=",
        row.final_status,
        "| example=",
        row.body_example,
    )


# =============================================================================
# 11. SUMMARY
# =============================================================================

summary = {
    "body_external": {
        "source_rows":
            len(
                body
            ),

        "unresolved_rows":
            len(
                unresolved_body_rows
            ),

        "occurrences":
            len(
                body_external
            ),

        "distinct_targets":
            total_targets,
    },

    "global_stage2": {
        "roots":
            len(
                root_set
            ),

        "related":
            len(
                related_set
            ),

        "worklist_union":
            len(
                worklist_set
            ),
    },

    "physical_corpus": {
        "folders":
            len(
                physical_rows
            ),

        "resolved_celex_identities":
            len(
                physical_by_celex
            ),

        "total_stage3_objects":
            sum(
                int(
                    row[
                        "stage3_objects"
                    ]
                )
                for row
                in physical_rows
            ),

        "total_stage4_chunks":
            sum(
                int(
                    row[
                        "stage4_chunks"
                    ]
                )
                for row
                in physical_rows
            ),
    },

    "body_target_coverage": {
        "total_targets":
            total_targets,

        "stage2_worklist":
            worklist_targets,

        "stage2_worklist_percent":
            pct(
                worklist_targets,
                total_targets,
            ),

        "as_root":
            root_targets,

        "as_related_any_root":
            related_targets,

        "physical":
            physical_targets,

        "physical_percent":
            pct(
                physical_targets,
                total_targets,
            ),

        "stage3_nonempty":
            parsed_targets,

        "stage3_nonempty_percent":
            pct(
                parsed_targets,
                total_targets,
            ),

        "stage4_nonempty":
            chunked_targets,

        "stage4_nonempty_percent":
            pct(
                chunked_targets,
                total_targets,
            ),

        "final_status_counts":
            status_counts,
    },

    "occurrence_weighted": {
        "covered_by_chunked_target":
            covered_occurrences,

        "total":
            len(
                body_external
            ),

        "percent":
            pct(
                covered_occurrences,
                len(
                    body_external
                ),
            ),
    },

    "missing_target_values":
        sorted(
            set(
                missing_final[
                    "target_celex"
                ]
            )
        ),

    "present_target_values":
        sorted(
            set(
                present_final[
                    "target_celex"
                ]
            )
        ),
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
# 12. ASSERTIONS
#
# Structural only.
# No expected final coverage is hard-coded.
# =============================================================================

checks = {
    "body_targets_51":
        total_targets
        == 51,

    "body_occurrences_613":
        len(
            body_external
        )
        == 613,

    "body_resolution_complete":
        len(
            unresolved_body_rows
        )
        == 0,

    "physical_inventory_nonzero":
        len(
            physical_rows
        )
        > 0,

    "classification_complete":
        sum(
            status_counts.values()
        )
        == total_targets,

    "stage4_subset_stage3":
        chunked_targets
        <= parsed_targets,

    "stage3_subset_physical":
        parsed_targets
        <= physical_targets,

    "physical_subset_targets":
        physical_targets
        <= total_targets,

    "worklist_subset_targets":
        worklist_targets
        <= total_targets,

    "present_plus_missing_equals_total":
        (
            len(
                present_final
            )
            + len(
                missing_final
            )
        )
        == total_targets,
}


print()
print("=" * 120)
print("8. ASSERTIONS")
print("=" * 120)


for name, ok in checks.items():

    print(
        name,
        "=>",
        "PASS"
        if ok
        else "FAIL",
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
    "Body target ledger :",
    LEDGER_CSV,
)

print(
    "Physical inventory :",
    PHYSICAL_CSV,
)

print("=" * 120)
print("FIN")
print("=" * 120)