from __future__ import annotations

from pathlib import Path
import inspect
import sys

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules import eli_scraper


RTS_FILE = PROJECT_ROOT / "data" / "RTS_links.xlsx"

TARGETS = {
    "32024R3117",
    "32025R2338",
}


print("=" * 120)
print("TEST 21e2 — ORIGINE DES TACHES DUPLIQUEES")
print("=" * 120)


# =============================================================================
# SOURCE DU RUN STAGE2
# =============================================================================

print()
print("=" * 120)
print("SOURCE RUNTIME eli_scraper.run")
print("=" * 120)

print(
    inspect.getsource(
        eli_scraper.run
    )
)


# =============================================================================
# EXCEL
# =============================================================================

print()
print("=" * 120)
print("RTS_LINKS")
print("=" * 120)

print(
    "Fichier :",
    RTS_FILE,
)

df = pd.read_excel(
    RTS_FILE,
    engine="openpyxl",
)

print(
    "Rows :",
    len(df),
)

print(
    "Columns :",
    df.columns.tolist(),
)


# =============================================================================
# NORMALISATION
# =============================================================================

def normalize(value) -> str:

    if pd.isna(value):
        return ""

    value = str(value).strip().upper()

    if value.endswith(".0"):
        value = value[:-2]

    return value


# =============================================================================
# RECHERCHE DANS TOUTES LES COLONNES
# =============================================================================

print()
print("=" * 120)
print("LIGNES CONTENANT LES TARGETS")
print("=" * 120)


for target in sorted(TARGETS):

    print()
    print("-" * 120)
    print("TARGET :", target)
    print("-" * 120)

    matches = []

    for index, row in df.iterrows():

        matching_columns = []

        for column in df.columns:

            value = normalize(
                row[column]
            )

            if target in value:

                matching_columns.append(
                    (
                        column,
                        row[column],
                    )
                )

        if matching_columns:

            matches.append(
                (
                    index,
                    row,
                    matching_columns,
                )
            )


    print(
        "Nombre de lignes :",
        len(matches),
    )


    for index, row, matching_columns in matches:

        print()
        print(
            "Excel row index :",
            index,
        )

        print(
            "Matching columns :",
            matching_columns,
        )


        for column in (
            "filename",
            "CELEX",
            "Type",
            "Year",
            "Number",
            "Related_to_URL",
            "Related_to_Type",
            "Related_to_Year",
            "Related_to_Number",
            "Related_to_CELEX",
        ):

            if column in df.columns:

                print(
                    f"{column} :",
                    row[column],
                )


# =============================================================================
# RECONSTRUCTION DES TUPLES POSSIBLES
# =============================================================================

print()
print("=" * 120)
print("TUPLES SOURCE / RELATED")
print("=" * 120)


source_tuples = []
related_tuples = []


required_source = {
    "Type",
    "Year",
    "Number",
}


if required_source.issubset(
    df.columns
):

    for _, row in df.iterrows():

        try:

            source_tuples.append(
                (
                    str(
                        row["Type"]
                    ).strip(),
                    int(
                        row["Year"]
                    ),
                    int(
                        row["Number"]
                    ),
                )
            )

        except Exception:
            pass


required_related = {
    "Related_to_Type",
    "Related_to_Year",
    "Related_to_Number",
}


if required_related.issubset(
    df.columns
):

    for _, row in df.iterrows():

        try:

            if (
                pd.isna(
                    row["Related_to_Type"]
                )
                or pd.isna(
                    row["Related_to_Year"]
                )
                or pd.isna(
                    row["Related_to_Number"]
                )
            ):
                continue

            related_tuples.append(
                (
                    str(
                        row["Related_to_Type"]
                    ).strip(),
                    int(
                        row["Related_to_Year"]
                    ),
                    int(
                        row["Related_to_Number"]
                    ),
                )
            )

        except Exception:
            pass


print(
    "source tuples raw :",
    len(source_tuples),
)

print(
    "source tuples unique :",
    len(set(source_tuples)),
)

print(
    "related tuples raw :",
    len(related_tuples),
)

print(
    "related tuples unique :",
    len(set(related_tuples)),
)


# =============================================================================
# CELEX CONSTRUCTION
# =============================================================================

TYPE_TO_CODE = {
    "regulation": "R",
    "directive": "L",
    "decision": "D",
}


def tuple_to_celex(item):

    doc_type, year, number = item

    code = TYPE_TO_CODE.get(
        str(doc_type).lower()
    )

    if not code:
        return None

    return (
        f"3{int(year):04d}"
        f"{code}"
        f"{int(number):04d}"
    )


# =============================================================================
# COMBIEN DE FOIS CHAQUE TARGET APPARAIT DANS LES TUPLES
# =============================================================================

print()
print("=" * 120)
print("TARGETS DANS LES TUPLES")
print("=" * 120)


for target in sorted(
    TARGETS
):

    src = [
        item
        for item in source_tuples
        if tuple_to_celex(item)
        == target
    ]

    rel = [
        item
        for item in related_tuples
        if tuple_to_celex(item)
        == target
    ]


    print()
    print(
        target
    )

    print(
        "source occurrences :",
        len(src),
    )

    print(
        "source unique :",
        sorted(
            set(src)
        ),
    )

    print(
        "related occurrences :",
        len(rel),
    )

    print(
        "related unique :",
        sorted(
            set(rel)
        ),
    )


# =============================================================================
# UNION DEDUPEE
# =============================================================================

ordered_all = []

seen = set()


for item in (
    source_tuples
    + related_tuples
):

    if item in seen:
        continue

    seen.add(item)
    ordered_all.append(item)


print()
print("=" * 120)
print("WORKLIST APPROXIMATIVE")
print("=" * 120)

print(
    "Union unique source + related :",
    len(ordered_all),
)


for target in sorted(
    TARGETS
):

    matching = [
        item
        for item in ordered_all
        if tuple_to_celex(item)
        == target
    ]

    print(
        target,
        "=>",
        matching,
    )


# =============================================================================
# SYNTHESE
# =============================================================================

print()
print("=" * 120)
print("SYNTHESE TEST 21e2")
print("=" * 120)

print(
    "RTS rows :",
    len(df),
)

print(
    "unique source tuples :",
    len(set(source_tuples)),
)

print(
    "unique related tuples :",
    len(set(related_tuples)),
)

print(
    "unique union tuples :",
    len(ordered_all),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)