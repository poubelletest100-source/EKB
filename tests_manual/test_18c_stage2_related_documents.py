from pathlib import Path
import sys
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 18c — PROPAGATION RTS_links -> STAGE2 ELI")
print("=" * 120)


# =============================================================================
# SIMULATION EXACTE DU RESULTAT 18b
# =============================================================================

df_links = pd.DataFrame(
    [
        {
            "CELEX": "32013L0036",
            "Type": "Directive",
            "Year": 2013,
            "Number": 36,

            # Relation directe présente dans RTS_links.xlsx
            "Related_to_Type": "Regulation",
            "Related_to_Year": 2014,
            "Related_to_Number": 530,
            "Related_to_CELEX": "32014R0530",
        }
    ]
)


print()
print("=" * 120)
print("INPUT RTS_links")
print("=" * 120)

print(
    df_links.to_string(
        index=False
    )
)


# =============================================================================
# VRAI HELPER RUNTIME
# =============================================================================

related = (
    eli_scraper._related_documents(
        df_links
    )
)


print()
print("=" * 120)
print("_related_documents")
print("=" * 120)

print(
    related.to_string(
        index=False
    )
)


# =============================================================================
# MEME LOGIQUE QUE eli_scraper.run
# =============================================================================

main_docs = (
    df_links[
        [
            "Type",
            "Year",
            "Number",
        ]
    ]
    .drop_duplicates()
)


all_docs = (
    pd.concat(
        [
            main_docs,
            related,
        ],
        ignore_index=True,
    )
    .dropna()
    .drop_duplicates()
)


print()
print("=" * 120)
print("DOCUMENTS STAGE2")
print("=" * 120)

print(
    all_docs.to_string(
        index=False
    )
)


# =============================================================================
# CONVERSION DE CONTROLE
# =============================================================================

def tuple_set(df):

    return {
        (
            str(row["Type"]),
            int(row["Year"]),
            int(row["Number"]),
        )
        for _, row in df.iterrows()
    }


docs = tuple_set(
    all_docs
)


SOURCE = (
    "Directive",
    2013,
    36,
)

B = (
    "Regulation",
    2014,
    530,
)

C = (
    "Regulation",
    2017,
    1486,
)


print()
print("=" * 120)
print("ASSERTIONS")
print("=" * 120)

print(
    "SOURCE transmis à Stage2 :",
    SOURCE in docs,
)

print(
    "B relation directe transmis à Stage2 :",
    B in docs,
)

print(
    "C descendant récursif transmis à Stage2 :",
    C in docs,
)


print()
print(
    "Nombre total documents Stage2 :",
    len(docs),
)


print()
print("=" * 120)
print("INTERPRETATION")
print("=" * 120)

print(
    "Attendu d'après Test18b :"
)

print(
    "SOURCE=True, B=True, C=False"
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)