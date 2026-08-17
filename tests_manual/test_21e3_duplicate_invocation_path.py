from __future__ import annotations

from collections import Counter
from pathlib import Path
import inspect
import sys

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from modules import eli_scraper
from modules import chunking


print("=" * 120)
print("TEST 21e3 — CHEMIN EXACT DES INVOCATIONS DUPLIQUEES")
print("=" * 120)


# =============================================================================
# SOURCE DES FONCTIONS PERTINENTES
# =============================================================================

FUNCTIONS = [
    ("eli_scraper.scrape_documents_parallel", eli_scraper.scrape_documents_parallel),
    ("eli_scraper.scrape_from_tuple", eli_scraper.scrape_from_tuple),
    ("eli_scraper.run", eli_scraper.run),
    ("chunking.run", chunking.run),
]


for label, function in FUNCTIONS:

    print()
    print("=" * 120)
    print(label)
    print("=" * 120)

    try:
        print(
            inspect.getsource(
                function
            )
        )
    except Exception as exc:
        print(
            "SOURCE ERROR :",
            repr(exc),
        )


# =============================================================================
# RECHERCHE DE TOUS LES APPELS AU SCRAPER DANS CHUNKING
# =============================================================================

print()
print("=" * 120)
print("REFERENCES ELI/SCRAPE DANS modules.chunking")
print("=" * 120)


chunking_source = inspect.getsource(
    chunking
)


for index, line in enumerate(
    chunking_source.splitlines(),
    start=1,
):

    lower = line.lower()

    if (
        "eli_scraper" in lower
        or "scrape_from_tuple" in lower
        or "scrape_documents_parallel" in lower
        or "find_eli" in lower
    ):

        print(
            f"{index:04d}:",
            line,
        )


# =============================================================================
# TEST 1 — RUN ELI_SCRAPER AVEC UNE WORKLIST QUI CONTIENT DES DOUBLONS
# SANS RESEAU : on remplace scrape_documents_parallel.
# =============================================================================

print()
print("=" * 120)
print("TEST 1 — eli_scraper.run() : worklist transmise")
print("=" * 120)


df = pd.DataFrame(
    [
        {
            "Type": "Regulation",
            "Year": 2013,
            "Number": 575,
            "Related_to_Type": "Regulation",
            "Related_to_Year": 2024,
            "Related_to_Number": 3117,
        },
        {
            "Type": "Regulation",
            "Year": 2012,
            "Number": 648,
            "Related_to_Type": "Regulation",
            "Related_to_Year": 2024,
            "Related_to_Number": 3117,
        },
        {
            "Type": "Regulation",
            "Year": 2013,
            "Number": 575,
            "Related_to_Type": "Regulation",
            "Related_to_Year": 2025,
            "Related_to_Number": 2338,
        },
        {
            "Type": "Regulation",
            "Year": 2012,
            "Number": 648,
            "Related_to_Type": "Regulation",
            "Related_to_Year": 2025,
            "Related_to_Number": 2338,
        },
    ]
)


captured_worklists = []


original_parallel = (
    eli_scraper
    .scrape_documents_parallel
)


def fake_parallel(
    documents,
    proxies=None,
    output_path=None,
    limit=None,
):

    copy = documents.copy()

    captured_worklists.append(
        copy
    )

    print(
        "fake scrape_documents_parallel rows :",
        len(copy),
    )

    print(
        copy.to_string(
            index=False
        )
    )

    return [
        True
        for _ in range(
            len(copy)
        )
    ]


eli_scraper.scrape_documents_parallel = (
    fake_parallel
)


try:

    result = eli_scraper.run(
        df,
        proxies={},
        limit=None,
    )

finally:

    eli_scraper.scrape_documents_parallel = (
        original_parallel
    )


print(
    "eli_scraper.run result count :",
    len(result),
)


if captured_worklists:

    worklist = captured_worklists[0]

    tuples = [
        tuple(row)
        for row in worklist[
            ["Type", "Year", "Number"]
        ].itertuples(
            index=False,
            name=None,
        )
    ]

    counter = Counter(
        tuples
    )

    print()
    print(
        "WORKLIST COUNTS :"
    )

    for key, count in sorted(
        counter.items()
    ):

        print(
            key,
            "=>",
            count,
        )


# =============================================================================
# TEST 2 — COMBIEN DE FOIS scrape_documents_parallel APPELLE scrape_from_tuple
# =============================================================================

print()
print("=" * 120)
print("TEST 2 — scrape_documents_parallel -> scrape_from_tuple")
print("=" * 120)


documents = pd.DataFrame(
    [
        ("Regulation", 2024, 3117),
        ("Regulation", 2025, 2338),
    ],
    columns=[
        "Type",
        "Year",
        "Number",
    ],
)


calls = []


original_scrape_from_tuple = (
    eli_scraper
    .scrape_from_tuple
)


def fake_scrape_from_tuple(
    document,
    proxies=None,
    output_path=None,
    **kwargs,
):

    calls.append(
        tuple(document)
    )

    print(
        "scrape_from_tuple CALL :",
        tuple(document),
    )

    return True


eli_scraper.scrape_from_tuple = (
    fake_scrape_from_tuple
)


try:

    parallel_result = (
        eli_scraper
        .scrape_documents_parallel(
            documents,
            proxies={},
            output_path=PROJECT_ROOT / "_test21e3_no_network",
            limit=None,
        )
    )

finally:

    eli_scraper.scrape_from_tuple = (
        original_scrape_from_tuple
    )


print()
print(
    "scrape_documents_parallel result count :",
    len(parallel_result),
)

print(
    "scrape_from_tuple calls :",
    len(calls),
)

print(
    "calls counter :",
    dict(
        Counter(
            calls
        )
    ),
)


# =============================================================================
# TEST 3 — SOURCE DU MODULE : NOMBRE D'OCCURRENCES scrape_from_tuple
# =============================================================================

print()
print("=" * 120)
print("TEST 3 — OCCURRENCES scrape_from_tuple DANS LES MODULES")
print("=" * 120)


for module_name, module in (
    ("eli_scraper", eli_scraper),
    ("chunking", chunking),
):

    source = inspect.getsource(
        module
    )

    occurrences = []

    for index, line in enumerate(
        source.splitlines(),
        start=1,
    ):

        if "scrape_from_tuple" in line:

            occurrences.append(
                (
                    index,
                    line.strip(),
                )
            )


    print()
    print(
        module_name,
        "=>",
        len(occurrences),
        "occurrence(s)",
    )

    for index, line in occurrences:

        print(
            f"{index:04d}:",
            line,
        )


# =============================================================================
# SYNTHESE
# =============================================================================

print()
print("=" * 120)
print("SYNTHESE TEST 21e3")
print("=" * 120)

print(
    "captured_worklists :",
    len(captured_worklists),
)

if captured_worklists:

    print(
        "captured_worklist_rows :",
        len(
            captured_worklists[0]
        ),
    )

print(
    "parallel_test_documents :",
    len(documents),
)

print(
    "parallel_scrape_from_tuple_calls :",
    len(calls),
)

print(
    "parallel_call_counter :",
    dict(
        Counter(calls)
    ),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)