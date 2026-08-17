from pathlib import Path
import sys

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19a — SEMANTIQUE ELI limit / max_documents")
print("=" * 120)


# =============================================================================
# DATASET
#
# 3 sources :
# S1, S2, S3
#
# 3 relations :
# R1, R2, R3
# =============================================================================

df_links = pd.DataFrame(
    [
        {
            "Type": "Directive",
            "Year": 2013,
            "Number": 36,
            "Related_to_Type": "Regulation",
            "Related_to_Year": 2014,
            "Related_to_Number": 530,
        },
        {
            "Type": "Regulation",
            "Year": 2013,
            "Number": 575,
            "Related_to_Type": "Regulation",
            "Related_to_Year": 2017,
            "Related_to_Number": 1486,
        },
        {
            "Type": "Regulation",
            "Year": 2022,
            "Number": 2554,
            "Related_to_Type": "Regulation",
            "Related_to_Year": 2018,
            "Related_to_Number": 688,
        },
    ]
)


print()
print("=" * 120)
print("INPUT")
print("=" * 120)

print(df_links.to_string(index=False))


# =============================================================================
# CONSTRUCTION REELLE DE all_docs
# =============================================================================

main_docs = (
    df_links[
        ["Type", "Year", "Number"]
    ]
    .drop_duplicates()
)

related_docs = (
    eli_scraper._related_documents(
        df_links
    )
)

all_docs = (
    pd.concat(
        [
            main_docs,
            related_docs,
        ],
        ignore_index=True,
    )
    .dropna()
    .drop_duplicates()
)


print()
print("=" * 120)
print("MAIN DOCS")
print("=" * 120)

print(main_docs.to_string(index=False))


print()
print("=" * 120)
print("RELATED DOCS")
print("=" * 120)

print(related_docs.to_string(index=False))


print()
print("=" * 120)
print("ALL DOCS — ORDRE REEL")
print("=" * 120)

print(all_docs.to_string(index=False))


# =============================================================================
# CAPTURE DES TUPLES TRAITES
#
# On remplace Parallel + delayed pour éviter réseau/process.
# =============================================================================

old_parallel = eli_scraper.Parallel
old_delayed = eli_scraper.delayed
old_scrape = eli_scraper.scrape_from_tuple


captured = []


def fake_scrape(
    doc_tuple,
    proxies=None,
    output_path=".",
):
    captured.append(doc_tuple)
    return True


def fake_delayed(func):

    def wrapper(*args, **kwargs):

        return (
            func,
            args,
            kwargs,
        )

    return wrapper


class FakeParallel:

    def __init__(
        self,
        n_jobs=None,
        verbose=None,
    ):
        pass

    def __call__(
        self,
        tasks,
    ):

        results = []

        for func, args, kwargs in tasks:

            results.append(
                func(
                    *args,
                    **kwargs,
                )
            )

        return results


try:

    eli_scraper.Parallel = FakeParallel
    eli_scraper.delayed = fake_delayed
    eli_scraper.scrape_from_tuple = fake_scrape


    for limit in [
        1,
        2,
        3,
        4,
        6,
        None,
    ]:

        captured.clear()


        results = (
            eli_scraper.scrape_documents_parallel(
                all_docs,
                proxies={},
                output_path=".",
                n_jobs=1,
                verbose=0,
                limit=limit,
            )
        )


        print()
        print("=" * 120)
        print(
            "LIMIT =",
            limit,
        )
        print("=" * 120)

        print(
            "Traités :",
            captured,
        )

        print(
            "Nombre :",
            len(captured),
        )


finally:

    eli_scraper.Parallel = old_parallel
    eli_scraper.delayed = old_delayed
    eli_scraper.scrape_from_tuple = old_scrape


print()
print("=" * 120)
print("ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)


# Selon la construction actuelle :
#
# limit=3 devrait consommer les trois sources.
# La première relation ne devrait arriver qu'à limit=4.

expected_sources = [
    ("Directive", 2013, 36),
    ("Regulation", 2013, 575),
    ("Regulation", 2022, 2554),
]


first_related = (
    "Regulation",
    2014,
    530,
)


# Reconstruction simple de la liste runtime
runtime_order = [
    (
        str(row["Type"]),
        int(row["Year"]),
        int(row["Number"]),
    )
    for _, row in all_docs.iterrows()
]


print(
    "Les 3 premières entrées sont les 3 sources :",
    runtime_order[:3]
    == expected_sources,
)


print(
    "Première relation en position 4 :",
    len(runtime_order) >= 4
    and runtime_order[3] == first_related,
)


print(
    "Avec limit=3 aucune relation ne serait traitée :",
    first_related
    not in runtime_order[:3],
)


print()
print(
    "Ordre complet :",
    runtime_order,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)