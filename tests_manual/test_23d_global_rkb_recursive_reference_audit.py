from __future__ import annotations

from collections import Counter
from pathlib import Path
import inspect
import json
import re
import sys

import pandas as pd


# =============================================================================
# PATHS
# =============================================================================

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT),
)

import modules.chunking as rkb_chunking


DATA_INPUT = (
    ROOT
    / "data"
    / "input"
)

RTS_XLSX = (
    ROOT
    / "data"
    / "RTS_links.xlsx"
)

OUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_23d"
)

OUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

FOLDER_CSV = (
    OUT_DIR
    / "global_recursive_reference_audit.csv"
)

REFERENCE_CSV = (
    OUT_DIR
    / "global_recursive_reference_targets.csv"
)

SUMMARY_JSON = (
    OUT_DIR
    / "summary.json"
)


print("=" * 120)
print("TEST 23d - AUDIT GLOBAL DE LA RECURSION RKB STAGE4")
print("=" * 120)


# =============================================================================
# 1. RUNTIME CONTRACT
# =============================================================================

required_attrs = [
    "_CELEX_REGEX",
    "_parse_celex_string",
    "extract_external_references",
]


missing_attrs = [
    name
    for name
    in required_attrs
    if not hasattr(
        rkb_chunking,
        name,
    )
]


if missing_attrs:

    raise RuntimeError(
        "Attributs runtime manquants : "
        + ", ".join(
            missing_attrs
        )
    )


CELEX_REGEX = (
    rkb_chunking
    ._CELEX_REGEX
)


print()
print("=" * 120)
print("1. RUNTIME RKB")
print("=" * 120)

print(
    "chunking module :",
    inspect.getfile(
        rkb_chunking
    ),
)

print(
    "CELEX regex :",
    repr(
        CELEX_REGEX.pattern
    ),
)


# =============================================================================
# 2. STAGE1 / STAGE2 WORKLIST
# =============================================================================

if not RTS_XLSX.exists():

    raise FileNotFoundError(
        RTS_XLSX
    )


rts = pd.read_excel(
    RTS_XLSX,
    engine="openpyxl",
    dtype=str,
).fillna("")


for column in [
    "CELEX",
    "Related_to_CELEX",
]:

    if column not in rts.columns:

        raise RuntimeError(
            f"Colonne RTS manquante : {column}"
        )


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


root_set = {
    normalize_celex(
        value
    )
    for value
    in rts[
        "CELEX"
    ]
    if normalize_celex(
        value
    )
}


related_set = {
    normalize_celex(
        value
    )
    for value
    in rts[
        "Related_to_CELEX"
    ]
    if normalize_celex(
        value
    )
}


worklist_set = (
    root_set
    | related_set
)


print()
print(
    "Stage2 roots :",
    len(
        root_set
    ),
)

print(
    "Stage2 related :",
    len(
        related_set
    ),
)

print(
    "Stage2 worklist union :",
    len(
        worklist_set
    ),
)


# =============================================================================
# 3. FOLDER -> BASIC CELEX
# =============================================================================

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


def folder_to_basic_celex(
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


# =============================================================================
# 4. TUPLE -> CELEX
# =============================================================================

TYPE_TO_CODE = {
    "Regulation": "R",
    "Directive": "L",
    "Decision": "D",

    "reg": "R",
    "dir": "L",
    "dec": "D",

    "R": "R",
    "L": "L",
    "D": "D",
}


def tuple_to_celex(
    value,
):

    if not value:
        return ""


    try:

        doc_type, year, number = (
            value
        )

    except Exception:

        return ""


    code = TYPE_TO_CODE.get(
        str(
            doc_type
        ),
    )


    if code is None:

        code = TYPE_TO_CODE.get(
            str(
                doc_type
            ).lower(),
        )


    if not code:

        return ""


    try:

        year = int(
            year
        )

        number = int(
            number
        )

    except Exception:

        return ""


    return (
        f"3{year:04d}"
        f"{code}"
        f"{number:04d}"
    )


# =============================================================================
# 5. JSON HELPERS
# =============================================================================

def load_json_list(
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


def stage3_json_files(
    folder,
):

    json_dir = (
        folder
        / "json"
    )


    if not json_dir.is_dir():

        return []


    return sorted(
        path
        for path
        in json_dir.glob(
            "*.json"
        )
        if (
            path.is_file()
            and not path.name.lower().endswith(
                "_chunked.json"
            )
        )
    )


# =============================================================================
# 6. GLOBAL AUDIT
# =============================================================================

if not DATA_INPUT.exists():

    raise FileNotFoundError(
        DATA_INPUT
    )


folder_rows = []

reference_rows = []


global_actual_targets = set()

global_manual_targets = set()

folders_with_literal_celex = 0

folders_with_actual_refs = 0

json_files_total = 0

stage3_objects_total = 0

literal_occurrences_total = 0


folders = sorted(
    [
        path
        for path
        in DATA_INPUT.iterdir()
        if path.is_dir()
    ],
    key=lambda path:
        path.name,
)


for folder in folders:

    base_celex = (
        folder_to_basic_celex(
            folder.name
        )
    )


    if (
        base_celex
        in root_set
        and base_celex
        in related_set
    ):

        corpus_role = (
            "ROOT_AND_RELATED"
        )


    elif base_celex in root_set:

        corpus_role = (
            "ROOT"
        )


    elif base_celex in related_set:

        corpus_role = (
            "RELATED"
        )


    else:

        corpus_role = (
            "OTHER"
        )


    json_files = (
        stage3_json_files(
            folder
        )
    )


    json_files_total += len(
        json_files
    )


    folder_objects = 0

    folder_literal_occurrences = 0

    folder_manual_targets = set()

    folder_actual_targets = set()

    function_manual_equal = True


    for json_file in json_files:

        payload = load_json_list(
            json_file
        )


        if payload is None:

            continue


        folder_objects += len(
            payload
        )


        manual_targets_this_file = set()

        literal_occurrences_this_file = 0


        for object_index, item in enumerate(
            payload
        ):

            if not isinstance(
                item,
                dict,
            ):

                continue


            text = str(
                item.get(
                    "text",
                    ""
                )
                or ""
            )


            metadata = item.get(
                "metadata",
                {}
            )


            if not isinstance(
                metadata,
                dict,
            ):

                metadata = {}


            source_article = str(
                metadata.get(
                    "Article_number",
                    ""
                )
                or ""
            )


            for match in (
                CELEX_REGEX.finditer(
                    text
                )
            ):

                literal_occurrences_this_file += 1


                celex_literal = (
                    match.group(1)
                    .upper()
                )


                parsed = (
                    rkb_chunking
                    ._parse_celex_string(
                        celex_literal
                    )
                )


                target_celex = (
                    tuple_to_celex(
                        parsed
                    )
                )


                if parsed is not None:

                    manual_targets_this_file.add(
                        parsed
                    )


                reference_rows.append(
                    {
                        "folder":
                            folder.name,

                        "source_celex":
                            base_celex,

                        "corpus_role":
                            corpus_role,

                        "json_file":
                            json_file.name,

                        "object_index":
                            object_index,

                        "source_article":
                            source_article,

                        "literal_celex":
                            celex_literal,

                        "parsed_tuple":
                            repr(
                                parsed
                            ),

                        "target_celex":
                            target_celex,

                        "target_is_self":
                            (
                                target_celex
                                == base_celex
                            ),

                        "target_already_in_stage2_worklist":
                            (
                                target_celex
                                in worklist_set
                            ),

                        "context":
                            text[
                                max(
                                    0,
                                    match.start()
                                    - 120,
                                ):
                                min(
                                    len(
                                        text
                                    ),
                                    match.end()
                                    + 120,
                                )
                            ],
                    }
                )


        actual_targets_this_file = (
            rkb_chunking
            .extract_external_references(
                json_file
            )
        )


        if (
            actual_targets_this_file
            != manual_targets_this_file
        ):

            function_manual_equal = False


        folder_literal_occurrences += (
            literal_occurrences_this_file
        )


        folder_manual_targets.update(
            manual_targets_this_file
        )


        folder_actual_targets.update(
            actual_targets_this_file
        )


    stage3_objects_total += (
        folder_objects
    )


    literal_occurrences_total += (
        folder_literal_occurrences
    )


    if folder_literal_occurrences > 0:

        folders_with_literal_celex += 1


    if folder_actual_targets:

        folders_with_actual_refs += 1


    global_manual_targets.update(
        folder_manual_targets
    )


    global_actual_targets.update(
        folder_actual_targets
    )


    actual_target_celexes = {
        tuple_to_celex(
            target
        )
        for target
        in folder_actual_targets
        if tuple_to_celex(
            target
        )
    }


    self_targets = {
        target
        for target
        in actual_target_celexes
        if target
        == base_celex
    }


    existing_worklist_targets = {
        target
        for target
        in actual_target_celexes
        if target
        in worklist_set
    }


    new_targets = {
        target
        for target
        in actual_target_celexes
        if target
        not in worklist_set
    }


    folder_rows.append(
        {
            "folder":
                folder.name,

            "base_celex":
                base_celex,

            "corpus_role":
                corpus_role,

            "stage3_json_files":
                len(
                    json_files
                ),

            "stage3_objects":
                folder_objects,

            "literal_celex_occurrences":
                folder_literal_occurrences,

            "manual_target_count":
                len(
                    folder_manual_targets
                ),

            "actual_target_count":
                len(
                    folder_actual_targets
                ),

            "function_equals_manual":
                function_manual_equal,

            "actual_target_celexes":
                "|".join(
                    sorted(
                        actual_target_celexes
                    )
                ),

            "self_target_count":
                len(
                    self_targets
                ),

            "existing_stage2_target_count":
                len(
                    existing_worklist_targets
                ),

            "new_target_count":
                len(
                    new_targets
                ),

            "new_targets":
                "|".join(
                    sorted(
                        new_targets
                    )
                ),
        }
    )


# =============================================================================
# 7. DATAFRAMES
# =============================================================================

folder_df = pd.DataFrame(
    folder_rows
)


reference_df = pd.DataFrame(
    reference_rows
)


folder_df.to_csv(
    FOLDER_CSV,
    index=False,
    encoding="utf-8-sig",
)


reference_df.to_csv(
    REFERENCE_CSV,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# 8. GLOBAL METRICS
# =============================================================================

global_actual_celexes = {
    tuple_to_celex(
        target
    )
    for target
    in global_actual_targets
    if tuple_to_celex(
        target
    )
}


global_manual_celexes = {
    tuple_to_celex(
        target
    )
    for target
    in global_manual_targets
    if tuple_to_celex(
        target
    )
}


global_new_targets = {
    target
    for target
    in global_actual_celexes
    if target
    not in worklist_set
}


global_existing_targets = {
    target
    for target
    in global_actual_celexes
    if target
    in worklist_set
}


global_self_targets = set()


for row in folder_rows:

    source = row[
        "base_celex"
    ]


    targets = {
        value
        for value
        in str(
            row[
                "actual_target_celexes"
            ]
        ).split(
            "|"
        )
        if value
    }


    if source in targets:

        global_self_targets.add(
            source
        )


role_counts = (
    folder_df[
        "corpus_role"
    ]
    .value_counts()
    .to_dict()
    if len(
        folder_df
    )
    else {}
)


print()
print("=" * 120)
print("2. PHYSICAL CORPUS")
print("=" * 120)

print(
    "Folders :",
    len(
        folder_df
    ),
)

print(
    "Folder roles :",
    role_counts,
)

print(
    "Stage3 JSON files :",
    json_files_total,
)

print(
    "Stage3 objects :",
    stage3_objects_total,
)


print()
print("=" * 120)
print("3. GLOBAL RKB CELEX DISCOVERY")
print("=" * 120)

print(
    "Literal CELEX occurrences :",
    literal_occurrences_total,
)

print(
    "Folders with literal CELEX :",
    folders_with_literal_celex,
    "/",
    len(
        folder_df
    ),
)

print(
    "Folders with extracted references :",
    folders_with_actual_refs,
    "/",
    len(
        folder_df
    ),
)

print(
    "Distinct actual target tuples :",
    len(
        global_actual_targets
    ),
)

print(
    "Distinct actual target CELEX :",
    len(
        global_actual_celexes
    ),
)

print(
    "Actual targets already in Stage2 worklist :",
    len(
        global_existing_targets
    ),
)

print(
    "Actual NEW targets outside Stage2 worklist :",
    len(
        global_new_targets
    ),
)

print(
    "Self-target source documents :",
    len(
        global_self_targets
    ),
)


if global_actual_celexes:

    print()
    print(
        "All actual discovered targets :"
    )

    for target in sorted(
        global_actual_celexes
    ):

        print(
            " ",
            target,
            "| in_stage2=",
            target
            in worklist_set,
        )


if global_new_targets:

    print()
    print(
        "NEW targets introduced by Stage4 :"
    )

    for target in sorted(
        global_new_targets
    ):

        print(
            " ",
            target,
        )


# =============================================================================
# 9. FOLDERS WITH REFERENCES
# =============================================================================

print()
print("=" * 120)
print("4. FOLDERS WITH NONZERO RKB REFERENCES")
print("=" * 120)


nonzero = folder_df[
    folder_df[
        "actual_target_count"
    ]
    > 0
].copy()


if len(
    nonzero
):

    print(
        nonzero[
            [
                "folder",
                "base_celex",
                "corpus_role",
                "literal_celex_occurrences",
                "actual_target_count",
                "actual_target_celexes",
                "new_targets",
            ]
        ]
        .to_string(
            index=False
        )
    )


else:

    print(
        "NONE"
    )


# =============================================================================
# 10. SELF-CONSISTENCY
# =============================================================================

all_function_manual_equal = bool(
    folder_df[
        "function_equals_manual"
    ].all()
) if len(
    folder_df
) else False


print()
print("=" * 120)
print("5. SELF-CONSISTENCY")
print("=" * 120)

print(
    "Function == manual replay for all folders :",
    all_function_manual_equal,
)

print(
    "Global actual == global manual :",
    global_actual_targets
    == global_manual_targets,
)


# =============================================================================
# 11. SUMMARY
# =============================================================================

summary = {
    "runtime": {
        "chunking_module":
            inspect.getfile(
                rkb_chunking
            ),

        "celex_regex":
            CELEX_REGEX.pattern,
    },

    "stage2": {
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
                folder_df
            ),

        "folder_role_counts":
            role_counts,

        "stage3_json_files":
            json_files_total,

        "stage3_objects":
            stage3_objects_total,
    },

    "rkb_reference_extraction": {
        "literal_celex_occurrences":
            literal_occurrences_total,

        "folders_with_literal_celex":
            folders_with_literal_celex,

        "folders_with_actual_references":
            folders_with_actual_refs,

        "distinct_actual_target_tuples":
            len(
                global_actual_targets
            ),

        "distinct_actual_target_celex":
            len(
                global_actual_celexes
            ),

        "actual_target_celex_values":
            sorted(
                global_actual_celexes
            ),

        "already_in_stage2_worklist":
            len(
                global_existing_targets
            ),

        "new_targets_outside_stage2_worklist":
            len(
                global_new_targets
            ),

        "new_target_values":
            sorted(
                global_new_targets
            ),

        "self_target_sources":
            sorted(
                global_self_targets
            ),
    },

    "consistency": {
        "function_equals_manual_all_folders":
            all_function_manual_equal,

        "global_function_equals_manual":
            (
                global_actual_targets
                == global_manual_targets
            ),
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
# 12. ASSERTIONS
#
# Structural only.
# We do NOT assert that reference count must be zero.
# =============================================================================

checks = {
    "physical_corpus_nonzero":
        len(
            folder_df
        )
        > 0,

    "stage3_files_nonzero":
        json_files_total
        > 0,

    "stage3_objects_nonzero":
        stage3_objects_total
        > 0,

    "folder_classification_complete":
        sum(
            role_counts.values()
        )
        == len(
            folder_df
        ),

    "function_equals_manual_all_folders":
        all_function_manual_equal,

    "global_function_equals_manual":
        (
            global_actual_targets
            == global_manual_targets
        ),

    "new_targets_subset_actual":
        global_new_targets.issubset(
            global_actual_celexes
        ),
}


print()
print("=" * 120)
print("6. ASSERTIONS")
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
    "Folder audit :",
    FOLDER_CSV,
)

print(
    "Reference occurrences :",
    REFERENCE_CSV,
)

print("=" * 120)
print("FIN")
print("=" * 120)