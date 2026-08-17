from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules import eli_scraper


# =============================================================================
# PATHS
# =============================================================================

RTS_FILE = PROJECT_ROOT / "data" / "RTS_links.xlsx"
RUN_LOG = PROJECT_ROOT / "full_run_20260814_output.txt"
INPUT_DIR = Path(config.DATA_PATH) / config.INPUTS_FOLDER

MANIFEST_CANDIDATES = [
    PROJECT_ROOT / "download_manifest.json",
    PROJECT_ROOT / "data" / "download_manifest.json",
]

DIAGNOSTIC_MAPPING = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_21e4_mapping.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "tests_manual"

STAGE1_CSV = OUTPUT_DIR / "test_21g_stage1_manifest.csv"
STAGE2_CSV = OUTPUT_DIR / "test_21g_stage2_ledger.csv"
FOLDERS_CSV = OUTPUT_DIR / "test_21g_folder_ledger.csv"
SUMMARY_MD = OUTPUT_DIR / "test_21g_summary.md"


print("=" * 120)
print("TEST 21g — LEDGER GLOBAL DU RUN 2026-08-14")
print("=" * 120)

print()
print("RTS_FILE             :", RTS_FILE)
print("RUN_LOG              :", RUN_LOG)
print("INPUT_DIR            :", INPUT_DIR)
print("DIAGNOSTIC_MAPPING   :", DIAGNOSTIC_MAPPING)


# =============================================================================
# HELPERS CELEX
# =============================================================================

TYPE_TO_CODE = {
    "regulation": "R",
    "directive": "L",
    "decision": "D",
}


def tuple_to_celex(
    doc_type: str,
    year: int,
    number: int,
) -> str | None:

    code = TYPE_TO_CODE.get(
        str(doc_type).strip().lower()
    )

    if not code:
        return None

    return (
        f"3{int(year):04d}"
        f"{code}"
        f"{int(number):04d}"
    )


def canonical_base_from_folder(
    value: str,
) -> str | None:

    value = str(value).strip().upper()

    # Base
    match = re.fullmatch(
        r"3(\d{4})([RLD])0*(\d+)",
        value,
    )

    if match:

        return (
            f"3{int(match.group(1)):04d}"
            f"{match.group(2)}"
            f"{int(match.group(3)):04d}"
        )

    # Consolidated
    match = re.fullmatch(
        r"0(\d{4})([RLD])0*(\d+)-(\d{8})",
        value,
    )

    if match:

        return (
            f"3{int(match.group(1)):04d}"
            f"{match.group(2)}"
            f"{int(match.group(3)):04d}"
        )

    return None


def celex_from_url(
    value: str | None,
) -> str | None:

    if not value:
        return None

    decoded = str(value)

    # On ne tente ici que des CELEX explicitement présents dans l'URL.
    match = re.search(
        r"CELEX[:=](3\d{4}[RLD]\d+)",
        decoded,
        flags=re.IGNORECASE,
    )

    if match:
        return match.group(1).upper()

    return None


def celex_from_manifest_filename(
    filename: str,
) -> str | None:

    value = Path(filename).name.upper()

    # Seulement un nom de fichier CELEX pur.
    # Évite d'interpréter ROOT_rel_d3_xxx comme CELEX.
    match = re.fullmatch(
        r"(3\d{4}[RLD]\d+)\.PDF",
        value,
    )

    if match:
        return match.group(1)

    return None


def celex_like_from_manifest_filename(
    filename: str,
) -> str | None:

    value = Path(filename).name.upper()

    match = re.fullmatch(
        r"([0-9]\d{4}[A-Z]\d+)\.PDF",
        value,
    )

    if match:
        return match.group(1)

    return None


def eli_base_identity(
    eli_url: str | None,
) -> str | None:

    if not eli_url:
        return None

    match = re.search(
        r"/eli/"
        r"(reg(?:_del|_impl)?|dir(?:_del|_impl)?|dec(?:_del|_impl)?)"
        r"/(\d{4})/(\d+)",
        str(eli_url),
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    family = match.group(1).lower()
    year = int(match.group(2))
    number = int(match.group(3))

    if family.startswith("reg"):
        code = "R"
    elif family.startswith("dir"):
        code = "L"
    elif family.startswith("dec"):
        code = "D"
    else:
        return None

    return (
        f"3{year:04d}"
        f"{code}"
        f"{number:04d}"
    )


# =============================================================================
# MANIFEST
# =============================================================================

manifest_path = None

for candidate in MANIFEST_CANDIDATES:

    if candidate.is_file():
        manifest_path = candidate
        break


if manifest_path is None:

    raise FileNotFoundError(
        "download_manifest.json introuvable"
    )


manifest = json.loads(
    manifest_path.read_text(
        encoding="utf-8"
    )
)


print()
print("MANIFEST             :", manifest_path)
print(
    "MANIFEST max depth  :",
    manifest.get("recursive_depth"),
)


# =============================================================================
# STAGE1 — FLATTEN MANIFEST TREE
# =============================================================================

stage1_records = []


def walk_manifest(
    node: dict,
    root_filename: str,
    parent_filename: str | None = None,
):

    filename = str(
        node.get(
            "filename",
            "",
        )
    )

    source_url = str(
        node.get(
            "source_url",
            "",
        )
    )

    depth = int(
        node.get(
            "depth",
            0,
        )
        or 0
    )

    celex_url = celex_from_url(
        source_url
    )

    celex_filename = (
        celex_from_manifest_filename(
            filename
        )
    )

    celex = (
        celex_url
        or celex_filename
    )

    celex_like_filename = (
        celex_like_from_manifest_filename(
            filename
        )
    )


    stage1_records.append(
        {
            "evidence_layer":
                "RUN_20260814",
            "root_filename":
                root_filename,
            "parent_filename":
                parent_filename,
            "filename":
                filename,
            "source_url":
                source_url,
            "depth":
                depth,
            "download_status":
                node.get(
                    "download_status",
                    (
                        "downloaded"
                        if depth > 1
                        else None
                    ),
                ),
            "celex":
                celex,
            "celex_like_filename":
                celex_like_filename,
            "supported_rld_celex":
                bool(celex),
            "children_count":
                len(
                    node.get(
                        "children",
                        [],
                    )
                    or []
                ),
        }
    )


    for child in (
        node.get(
            "children",
            [],
        )
        or []
    ):

        walk_manifest(
            child,
            root_filename=root_filename,
            parent_filename=filename,
        )


for root in manifest.get(
    "documents",
    []
):

    walk_manifest(
        root,
        root_filename=str(
            root.get(
                "filename",
                "",
            )
        ),
    )


stage1_df = pd.DataFrame(
    stage1_records
)


# =============================================================================
# STAGE2 EXACT WORKLIST
# =============================================================================

rts_df = pd.read_excel(
    RTS_FILE,
    engine="openpyxl",
)


main_df = (
    rts_df[
        [
            "Type",
            "Year",
            "Number",
        ]
    ]
    .drop_duplicates()
)


related_df = (
    eli_scraper
    ._related_documents(
        rts_df
    )
)


all_docs = (
    pd.concat(
        [
            main_df,
            related_df,
        ],
        ignore_index=True,
    )
    .dropna()
    .drop_duplicates()
)


root_celexes = {
    tuple_to_celex(
        str(row["Type"]),
        int(row["Year"]),
        int(row["Number"]),
    )
    for _, row in main_df.iterrows()
}


stage2_rows = []


for _, row in all_docs.iterrows():

    doc_type = str(
        row["Type"]
    )

    year = int(
        row["Year"]
    )

    number = int(
        row["Number"]
    )

    requested_celex = (
        tuple_to_celex(
            doc_type,
            year,
            number,
        )
    )


    stage2_rows.append(
        {
            "evidence_layer":
                "RUN_20260814",
            "requested_celex":
                requested_celex,
            "doc_type":
                doc_type,
            "year":
                year,
            "number":
                number,
            "origin":
                (
                    "ROOT"
                    if requested_celex
                    in root_celexes
                    else "DIRECT_RELATED"
                ),
        }
    )


stage2_df = pd.DataFrame(
    stage2_rows
)


# =============================================================================
# STAGE1 -> STAGE2 PROPAGATION
# =============================================================================

stage2_celexes = set(
    stage2_df[
        "requested_celex"
    ].dropna()
)


stage1_df[
    "propagated_to_stage2"
] = stage1_df[
    "celex"
].isin(
    stage2_celexes
)


stage1_by_celex = defaultdict(
    list
)


for _, row in stage1_df.iterrows():

    celex = row["celex"]

    if pd.isna(celex):
        continue

    stage1_by_celex[
        celex
    ].append(
        row.to_dict()
    )


# =============================================================================
# RUN LOG
# =============================================================================

log_text = RUN_LOG.read_text(
    encoding="utf-8",
    errors="replace",
)

log_lines = log_text.splitlines()


# -----------------------------------------------------------------------------
# 198 ELI introuvable
# -----------------------------------------------------------------------------

eli_not_found_pattern = re.compile(
    r"\[eli_scraper\] ELI introuvable : "
    r"([^/\r\n]+)/(\d{4})/(\d+)"
)


eli_not_found = {}


for doc_type, year, number in (
    eli_not_found_pattern.findall(
        log_text
    )
):

    celex = tuple_to_celex(
        doc_type,
        int(year),
        int(number),
    )

    if celex:

        eli_not_found[
            celex
        ] = (
            f"{doc_type}/{year}/{number}"
        )


# -----------------------------------------------------------------------------
# 6 CELEX extraction failures
# -----------------------------------------------------------------------------

celex_extract_fail_pattern = re.compile(
    r"\[eli_scraper\] Échec pour "
    r"(https?://\S+?)"
    r"\s*:\s*Impossible d'identifier le CELEX"
)


celex_extract_fail_urls = (
    celex_extract_fail_pattern.findall(
        log_text
    )
)


celex_extract_fail = defaultdict(
    list
)


for eli_url in celex_extract_fail_urls:

    base = eli_base_identity(
        eli_url
    )

    if base:

        celex_extract_fail[
            base
        ].append(
            eli_url
        )


# -----------------------------------------------------------------------------
# Success physical targets
# -----------------------------------------------------------------------------

success_pattern = re.compile(
    r"\[eli_scraper\] Contenu enregistr[^\n]*?"
    r"dans\s*:\s*(.+)"
)


success_paths = [
    value.strip()
    for value in (
        success_pattern.findall(
            log_text
        )
    )
]


success_targets = [
    Path(value).name
    for value in success_paths
]


success_target_counts = Counter(
    success_targets
)


# -----------------------------------------------------------------------------
# Stage1 / other errors
# -----------------------------------------------------------------------------

indirectobject_lines = [
    line
    for line in log_lines
    if (
        "[rts_download] Échec lecture des liens"
        in line
        and "IndirectObject" in line
    )
]


rts_other_error_lines = [
    line
    for line in log_lines
    if (
        line.startswith(
            "[rts_download] Échec"
        )
        and "Échec lecture des liens"
        not in line
    )
]


winerror32_lines = [
    line
    for line in log_lines
    if "WinError 32" in line
]


xml_html_warning_count = sum(
    "XMLParsedAsHTMLWarning"
    in line
    for line in log_lines
)


pipeline_finished = (
    "Pipeline terminée"
    in log_text
)


# =============================================================================
# RUN ORIGINAL STAGE2 STATUS
# =============================================================================

def original_stage2_status(
    requested_celex: str,
):

    if requested_celex in eli_not_found:

        return (
            "FAIL_ELI_NOT_FOUND",
            eli_not_found[
                requested_celex
            ],
            "DIRECT_FROM_RUN_LOG",
        )


    if requested_celex in celex_extract_fail:

        return (
            "FAIL_CELEX_EXTRACTION",
            " | ".join(
                celex_extract_fail[
                    requested_celex
                ]
            ),
            (
                "RUN_LOG_ELI_URL_IDENTITY_MAPPING"
            ),
        )


    # 259 tasks =
    # 198 ELI_NOT_FOUND
    # + 6 CELEX extraction failures
    # + 55 Contenu enregistré.
    #
    # Therefore the remaining tasks returned through
    # the success branch, but the log does not state
    # requested_celex next to Contenu enregistré.
    return (
        "SUCCESS_BY_GLOBAL_COMPLEMENT",
        "",
        (
            "INFERRED_FROM_EXHAUSTIVE_TASK_COUNTS;"
            "TARGET_NOT_ATTRIBUTABLE_PER_REQUEST_FROM_LOG"
        ),
    )


stage2_status = []


for _, row in stage2_df.iterrows():

    status, detail, confidence = (
        original_stage2_status(
            row[
                "requested_celex"
            ]
        )
    )

    stage2_status.append(
        (
            status,
            detail,
            confidence,
        )
    )


stage2_df[
    "original_stage2_status"
] = [
    item[0]
    for item in stage2_status
]

stage2_df[
    "original_failure_detail"
] = [
    item[1]
    for item in stage2_status
]

stage2_df[
    "original_status_evidence"
] = [
    item[2]
    for item in stage2_status
]


# =============================================================================
# STAGE1 INFO PER STAGE2 TASK
# =============================================================================

manifest_depths = []
manifest_roots = []
manifest_nodes_count = []


for celex in stage2_df[
    "requested_celex"
]:

    nodes = stage1_by_celex.get(
        celex,
        [],
    )

    manifest_nodes_count.append(
        len(nodes)
    )

    manifest_depths.append(
        ",".join(
            str(value)
            for value in sorted(
                {
                    int(node["depth"])
                    for node in nodes
                }
            )
        )
    )

    manifest_roots.append(
        " | ".join(
            sorted(
                {
                    str(
                        node["root_filename"]
                    )
                    for node in nodes
                }
            )
        )
    )


stage2_df[
    "stage1_manifest_occurrences"
] = manifest_nodes_count

stage2_df[
    "stage1_depths"
] = manifest_depths

stage2_df[
    "stage1_manifest_roots"
] = manifest_roots


# =============================================================================
# FILESYSTEM FINAL
# =============================================================================

folder_records = []


for folder in sorted(
    [
        path
        for path in INPUT_DIR.iterdir()
        if path.is_dir()
    ],
    key=lambda path: path.name,
):

    folder_base = (
        canonical_base_from_folder(
            folder.name
        )
    )


    eli_file = (
        folder
        / "eli_url.txt"
    )

    eli_url = (
        eli_file.read_text(
            encoding="utf-8",
            errors="replace",
        ).strip()
        if eli_file.is_file()
        else None
    )


    eli_base = (
        eli_base_identity(
            eli_url
        )
    )


    def files_in(
        name: str,
    ):

        path = folder / name

        if not path.is_dir():
            return []

        return [
            item
            for item in path.rglob("*")
            if item.is_file()
        ]


    xml_files = files_in("xml")
    pdf_files = files_in("pdf")
    html_files = files_in("html")
    json_files = files_in("json")
    txt_files = files_in("txt")


    article_objects = None
    chunk_objects = None


    for path in json_files:

        try:

            data = json.loads(
                path.read_text(
                    encoding="utf-8"
                )
            )

        except Exception:
            continue

        if not isinstance(
            data,
            list
        ):
            continue

        if path.name.endswith(
            "_chunked.json"
        ):

            chunk_objects = len(data)

        else:

            article_objects = len(data)


    if (
        xml_files
        and pdf_files
        and html_files
        and article_objects is not None
        and chunk_objects is not None
    ):

        physical_state = (
            "COMPLETE_PRESENCE"
        )

    elif (
        not xml_files
        and not pdf_files
        and not html_files
    ):

        physical_state = (
            "NO_MANIFESTATIONS"
        )

    else:

        physical_state = (
            "PARTIAL"
        )


    folder_records.append(
        {
            "evidence_layer":
                "RUN_20260814_FINAL_FILESYSTEM",
            "folder":
                folder.name,
            "folder_base_celex":
                folder_base,
            "eli_url":
                eli_url,
            "eli_base_celex":
                eli_base,
            "folder_eli_identity_match":
                (
                    folder_base
                    == eli_base
                    if (
                        folder_base
                        and eli_base
                    )
                    else None
                ),
            "xml_files":
                len(xml_files),
            "pdf_files":
                len(pdf_files),
            "html_files":
                len(html_files),
            "json_files":
                len(json_files),
            "txt_files":
                len(txt_files),
            "stage3_objects":
                article_objects,
            "stage4_chunks":
                chunk_objects,
            "physical_state":
                physical_state,
        }
    )


folder_df = pd.DataFrame(
    folder_records
)


folders_by_base = defaultdict(
    list
)


for _, row in folder_df.iterrows():

    base = row[
        "folder_base_celex"
    ]

    if pd.isna(base):
        continue

    folders_by_base[
        base
    ].append(
        row.to_dict()
    )


# =============================================================================
# ADD FILESYSTEM INFO TO STAGE2 LEDGER
# =============================================================================

same_base_folders = []
same_base_states = []
same_base_objects = []
same_base_chunks = []


for requested in stage2_df[
    "requested_celex"
]:

    matches = folders_by_base.get(
        requested,
        [],
    )

    same_base_folders.append(
        " | ".join(
            sorted(
                str(
                    item["folder"]
                )
                for item in matches
            )
        )
    )

    same_base_states.append(
        " | ".join(
            sorted(
                {
                    str(
                        item[
                            "physical_state"
                        ]
                    )
                    for item in matches
                }
            )
        )
    )


    object_values = [
        int(
            item["stage3_objects"]
        )
        for item in matches
        if pd.notna(
            item["stage3_objects"]
        )
    ]


    chunk_values = [
        int(
            item["stage4_chunks"]
        )
        for item in matches
        if pd.notna(
            item["stage4_chunks"]
        )
    ]


    same_base_objects.append(
        sum(object_values)
        if object_values
        else None
    )

    same_base_chunks.append(
        sum(chunk_values)
        if chunk_values
        else None
    )


stage2_df[
    "final_same_base_folders"
] = same_base_folders

stage2_df[
    "final_same_base_states"
] = same_base_states

stage2_df[
    "final_stage3_objects_same_base"
] = same_base_objects

stage2_df[
    "final_stage4_chunks_same_base"
] = same_base_chunks


# =============================================================================
# POST-RUN DIAGNOSTIC MAPPING 21e4
# =============================================================================

diagnostic_available = (
    DIAGNOSTIC_MAPPING.is_file()
)


if diagnostic_available:

    diagnostic_df = pd.read_csv(
        DIAGNOSTIC_MAPPING
    )

    diagnostic_df[
        "requested_celex"
    ] = diagnostic_df[
        "requested_celex"
    ].astype(str)


    diag_lookup = {
        row[
            "requested_celex"
        ]: row.to_dict()
        for _, row in diagnostic_df.iterrows()
    }


else:

    diagnostic_df = pd.DataFrame()
    diag_lookup = {}


diag_eli_url = []
diag_id_local = []
diag_target = []
diag_identity_match = []
diag_status = []


for requested in stage2_df[
    "requested_celex"
]:

    item = diag_lookup.get(
        requested
    )

    if not item:

        diag_eli_url.append(None)
        diag_id_local.append(None)
        diag_target.append(None)
        diag_identity_match.append(None)
        diag_status.append(
            "DIAGNOSTIC_NOT_AVAILABLE"
        )
        continue


    diag_eli_url.append(
        item.get(
            "eli_url"
        )
    )

    diag_id_local.append(
        item.get(
            "id_local"
        )
    )

    diag_target.append(
        item.get(
            "target_base_celex"
        )
    )

    diag_identity_match.append(
        item.get(
            "identity_match"
        )
    )

    diag_status.append(
        item.get(
            "status"
        )
    )


stage2_df[
    "diagnostic_current_eli_url"
] = diag_eli_url

stage2_df[
    "diagnostic_current_id_local"
] = diag_id_local

stage2_df[
    "diagnostic_current_target_base"
] = diag_target

stage2_df[
    "diagnostic_current_identity_match"
] = diag_identity_match

stage2_df[
    "diagnostic_current_status"
] = diag_status


stage2_df[
    "diagnostic_evidence_layer"
] = (
    "DIAGNOSTIC_POST_RUN_21e4"
    if diagnostic_available
    else "NOT_AVAILABLE"
)


# =============================================================================
# FLAGS
# =============================================================================

flags_column = []


for _, row in stage2_df.iterrows():

    flags = []


    if (
        row["origin"] == "ROOT"
        and not row[
            "final_same_base_folders"
        ]
    ):

        flags.append(
            "ROOT_NO_FINAL_FOLDER"
        )


    if (
        row[
            "original_stage2_status"
        ]
        == "FAIL_ELI_NOT_FOUND"
    ):

        flags.append(
            "RUN_ELI_NOT_FOUND"
        )


    if (
        row[
            "original_stage2_status"
        ]
        == "FAIL_CELEX_EXTRACTION"
    ):

        flags.append(
            "RUN_CELEX_EXTRACTION_FAILED"
        )


    if (
        "NO_MANIFESTATIONS"
        in str(
            row[
                "final_same_base_states"
            ]
        )
    ):

        flags.append(
            "FINAL_NO_MANIFESTATIONS"
        )


    diagnostic_match = row[
        "diagnostic_current_identity_match"
    ]

    if (
        pd.notna(
            diagnostic_match
        )
        and str(
            diagnostic_match
        ).strip().lower()
        in {
            "false",
            "0",
        }
    ):

        flags.append(
            "POST_RUN_IDENTITY_MISMATCH"
        )


    flags_column.append(
        " | ".join(
            flags
        )
    )


stage2_df[
    "flags"
] = flags_column


# =============================================================================
# STAGE1 NON-PROPAGATED
# =============================================================================

stage1_depth_counts = Counter(
    int(value)
    for value in stage1_df[
        "depth"
    ]
)


depth3_df = stage1_df[
    stage1_df["depth"] >= 3
].copy()


depth3_not_propagated = depth3_df[
    ~depth3_df[
        "propagated_to_stage2"
    ]
]


# =============================================================================
# ROOT SUMMARY
# =============================================================================

root_ledger = stage2_df[
    stage2_df[
        "origin"
    ]
    == "ROOT"
].copy()


# =============================================================================
# CONSISTENCY CHECKS
# =============================================================================

status_counts = Counter(
    stage2_df[
        "original_stage2_status"
    ]
)


complete_folders = folder_df[
    folder_df[
        "physical_state"
    ]
    == "COMPLETE_PRESENCE"
]


no_manifest_folders = folder_df[
    folder_df[
        "physical_state"
    ]
    == "NO_MANIFESTATIONS"
]


total_objects = int(
    folder_df[
        "stage3_objects"
    ]
    .fillna(0)
    .sum()
)


total_chunks = int(
    folder_df[
        "stage4_chunks"
    ]
    .fillna(0)
    .sum()
)


duplicate_success_targets = {
    key: value
    for key, value
    in success_target_counts.items()
    if value > 1
}


# =============================================================================
# SAVE CSV
# =============================================================================

stage1_df.sort_values(
    by=[
        "depth",
        "root_filename",
        "filename",
    ]
).to_csv(
    STAGE1_CSV,
    index=False,
    encoding="utf-8-sig",
)


stage2_df.sort_values(
    by=[
        "origin",
        "requested_celex",
    ]
).to_csv(
    STAGE2_CSV,
    index=False,
    encoding="utf-8-sig",
)


folder_df.sort_values(
    by="folder"
).to_csv(
    FOLDERS_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# CONSOLE REPORT
# =============================================================================

print()
print("=" * 120)
print("1. STAGE1 — MANIFEST")
print("=" * 120)

print(
    "manifest_nodes :",
    len(stage1_df),
)

print(
    "depth_counts :",
    dict(
        sorted(
            stage1_depth_counts.items()
        )
    ),
)

print(
    "depth>=3_nodes :",
    len(depth3_df),
)

print(
    "depth>=3_not_propagated :",
    len(depth3_not_propagated),
)


for _, row in (
    depth3_not_propagated.iterrows()
):

    print(
        "  ",
        row["filename"],
        "| depth=",
        row["depth"],
        "| parent=",
        row["parent_filename"],
        "| celex=",
        row["celex"],
        "| url=",
        row["source_url"],
    )


print()
print("=" * 120)
print("2. STAGE2 — RUN ORIGINAL")
print("=" * 120)

print(
    "stage2_tasks :",
    len(stage2_df),
)

print(
    "roots :",
    len(root_ledger),
)

print(
    "direct_related :",
    len(stage2_df)
    - len(root_ledger),
)

print(
    "original_status_counts :",
    dict(
        status_counts
    ),
)

print(
    "ELI introuvable log cases :",
    len(eli_not_found),
)

print(
    "CELEX extraction fail URLs :",
    len(
        celex_extract_fail_urls
    ),
)

print(
    "Contenu enregistré messages :",
    len(success_targets),
)

print(
    "Unique success targets :",
    len(success_target_counts),
)

print(
    "Duplicate success targets :",
    duplicate_success_targets,
)


print()
print("=" * 120)
print("3. ROOTS — FINAL")
print("=" * 120)


for _, row in root_ledger.sort_values(
    "requested_celex"
).iterrows():

    print(
        row[
            "requested_celex"
        ],
        "| run=",
        row[
            "original_stage2_status"
        ],
        "| folders=",
        row[
            "final_same_base_folders"
        ]
        or "NONE",
        "| objects=",
        row[
            "final_stage3_objects_same_base"
        ],
        "| chunks=",
        row[
            "final_stage4_chunks_same_base"
        ],
        "| flags=",
        row[
            "flags"
        ],
    )


print()
print("=" * 120)
print("4. FILESYSTEM FINAL")
print("=" * 120)

print(
    "folders :",
    len(folder_df),
)

print(
    "complete_presence :",
    len(complete_folders),
)

print(
    "no_manifestations :",
    len(no_manifest_folders),
)

print(
    "total_stage3_objects :",
    total_objects,
)

print(
    "total_stage4_chunks :",
    total_chunks,
)


for _, row in (
    no_manifest_folders.iterrows()
):

    print(
        "NO_MANIFESTATIONS :",
        row["folder"],
        "| ELI=",
        row["eli_url"],
    )


print()
print("=" * 120)
print("5. RUN ERRORS / OBSERVABILITY")
print("=" * 120)

print(
    "IndirectObject link-read errors :",
    len(indirectobject_lines),
)

print(
    "Other rts_download error lines :",
    len(rts_other_error_lines),
)

print(
    "WinError32 :",
    len(winerror32_lines),
)

print(
    "XMLParsedAsHTMLWarning occurrences :",
    xml_html_warning_count,
)

print(
    "Pipeline termination message present :",
    pipeline_finished,
)


print()
print("=" * 120)
print("6. POST-RUN DIAGNOSTIC 21e4")
print("=" * 120)

print(
    "diagnostic_mapping_available :",
    diagnostic_available,
)


if diagnostic_available:

    diag_ok = diagnostic_df[
        diagnostic_df[
            "status"
        ]
        == "OK"
    ]


    diag_mismatch = diag_ok[
        diagnostic_df.loc[
            diag_ok.index,
            "identity_match"
        ].astype(str).str.lower()
        == "false"
    ]


    print(
        "diagnostic rows :",
        len(diagnostic_df),
    )

    print(
        "diagnostic OK :",
        len(diag_ok),
    )

    print(
        "diagnostic identity mismatches :",
        len(diag_mismatch),
    )


    for _, row in (
        diag_mismatch.sort_values(
            "requested_celex"
        ).iterrows()
    ):

        print(
            row[
                "requested_celex"
            ],
            "->",
            row[
                "target_base_celex"
            ],
            "| id_local=",
            row[
                "id_local"
            ],
            "| ELI=",
            row[
                "eli_url"
            ],
        )


# =============================================================================
# EXPECTED INVARIANTS
# =============================================================================

print()
print("=" * 120)
print("7. INVARIANTS / ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)


checks = {
    "manifest_nodes_264":
        len(stage1_df) == 264,

    "depth1_19":
        stage1_depth_counts.get(
            1,
            0
        ) == 19,

    "depth2_240":
        stage1_depth_counts.get(
            2,
            0
        ) == 240,

    "depth3_5":
        stage1_depth_counts.get(
            3,
            0
        ) == 5,

    "stage2_tasks_259":
        len(stage2_df) == 259,

    "roots_19":
        len(root_ledger) == 19,

    "eli_not_found_198":
        len(eli_not_found) == 198,

    "celex_extract_fail_6":
        len(
            celex_extract_fail_urls
        ) == 6,

    "success_messages_55":
        len(success_targets) == 55,

    "final_folders_53":
        len(folder_df) == 53,

    "complete_folders_52":
        len(complete_folders) == 52,

    "no_manifestations_1":
        len(no_manifest_folders) == 1,

    "objects_1771":
        total_objects == 1771,

    "chunks_7440":
        total_chunks == 7440,

    "indirectobject_114":
        len(
            indirectobject_lines
        ) == 114,

    "winerror32_1":
        len(
            winerror32_lines
        ) == 1,

    "pipeline_finished":
        pipeline_finished,
}


for key, value in checks.items():

    print(
        key,
        "=>",
        "PASS"
        if value
        else "FAIL",
    )


# =============================================================================
# MARKDOWN SUMMARY
# =============================================================================

lines = []

lines.append(
    "# Test 21g — Ledger global du run 2026-08-14"
)

lines.append("")

lines.append(
    "## Contrat de preuve"
)

lines.append("")

lines.append(
    "- `RUN_20260814` : données issues du manifest, de RTS_links.xlsx, "
    "du log original et du filesystem final."
)

lines.append(
    "- `DIAGNOSTIC_POST_RUN_21e4` : résolution ELI refaite après le run. "
    "Elle ne doit jamais être interprétée comme l'état exact du réseau "
    "pendant le run du 14/08."
)

lines.append("")

lines.append(
    "## Stage 1"
)

lines.append("")

lines.append(
    f"- Nœuds manifest : **{len(stage1_df)}**"
)

lines.append(
    f"- Profondeurs : **{dict(sorted(stage1_depth_counts.items()))}**"
)

lines.append(
    f"- Nœuds profondeur >=3 non propagés à Stage2 : "
    f"**{len(depth3_not_propagated)}**"
)

lines.append(
    f"- Erreurs `IndirectObject` : **{len(indirectobject_lines)}**"
)

lines.append("")

lines.append(
    "## Stage 2 — run original"
)

lines.append("")

lines.append(
    f"- Worklist : **{len(stage2_df)}**"
)

lines.append(
    f"- Roots : **{len(root_ledger)}**"
)

lines.append(
    f"- Direct related : **{len(stage2_df) - len(root_ledger)}**"
)

lines.append(
    f"- `ELI introuvable` : **{len(eli_not_found)}**"
)

lines.append(
    f"- Échecs extraction CELEX : **{len(celex_extract_fail_urls)}**"
)

lines.append(
    f"- Messages `Contenu enregistré` : **{len(success_targets)}**"
)

lines.append(
    f"- Targets physiques distinctes annoncées : "
    f"**{len(success_target_counts)}**"
)

lines.append(
    f"- Targets annoncées plusieurs fois : "
    f"**{duplicate_success_targets}**"
)

lines.append("")

lines.append(
    "## Filesystem final"
)

lines.append("")

lines.append(
    f"- Dossiers : **{len(folder_df)}**"
)

lines.append(
    f"- Complets présence : **{len(complete_folders)}**"
)

lines.append(
    f"- Sans manifestations : **{len(no_manifest_folders)}**"
)

lines.append(
    f"- Objets Stage3 : **{total_objects}**"
)

lines.append(
    f"- Chunks Stage4 : **{total_chunks}**"
)

lines.append("")

lines.append(
    "## Roots"
)

lines.append("")

lines.append(
    "| CELEX | Stage2 original | Dossier final même identité | "
    "Objets | Chunks | Flags |"
)

lines.append(
    "|---|---|---|---:|---:|---|"
)


for _, row in root_ledger.sort_values(
    "requested_celex"
).iterrows():

    lines.append(
        f"| {row['requested_celex']} "
        f"| {row['original_stage2_status']} "
        f"| {row['final_same_base_folders'] or 'NONE'} "
        f"| {row['final_stage3_objects_same_base'] or 0} "
        f"| {row['final_stage4_chunks_same_base'] or 0} "
        f"| {row['flags']} |"
    )


lines.append("")

lines.append(
    "## Diagnostics post-run"
)

lines.append("")

lines.append(
    "Les résultats 21e4 sont conservés dans des colonnes séparées. "
    "Ils servent à démontrer des défauts de résolution et de collision, "
    "mais ne réécrivent pas l'état historique du run."
)

lines.append("")

lines.append(
    "## Invariants"
)

lines.append("")


for key, value in checks.items():

    lines.append(
        f"- `{key}` : "
        f"**{'PASS' if value else 'FAIL'}**"
    )


SUMMARY_MD.write_text(
    "\n".join(lines),
    encoding="utf-8",
)


# =============================================================================
# FINAL
# =============================================================================

print()
print("=" * 120)
print("8. ARTEFACTS")
print("=" * 120)

print(
    "Stage1 ledger :",
    STAGE1_CSV,
)

print(
    "Stage2 ledger :",
    STAGE2_CSV,
)

print(
    "Folder ledger :",
    FOLDERS_CSV,
)

print(
    "Summary MD :",
    SUMMARY_MD,
)


print()
print("=" * 120)

if all(
    checks.values()
):

    print(
        "TEST 21g : PASS — tous les invariants principaux "
        "du run global sont réconciliés."
    )

else:

    print(
        "TEST 21g : ATTENTION — au moins un invariant diffère ; "
        "examiner les FAIL avant toute synthèse finale."
    )

print("=" * 120)
print("FIN")
print("=" * 120)