from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import re
import sys
import time

from bs4 import BeautifulSoup
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules import eli_scraper


RTS_FILE = PROJECT_ROOT / "data" / "RTS_links.xlsx"
WORKERS = 16


print("=" * 120)
print("TEST 21e4 — COLLISIONS POST-RÉSOLUTION ELI / id_local")
print("=" * 120)

print()
print("RTS_FILE       :", RTS_FILE)
print("ELI_BASE_URL   :", config.ELI_BASE_URL)
print("REFERENCE_DATE :", config.REFERENCE_DATE)
print("WORKERS        :", WORKERS)


# =============================================================================
# WORKLIST EXACTE STAGE2
# =============================================================================

df = pd.read_excel(
    RTS_FILE,
    engine="openpyxl",
)

main = (
    df[
        ["Type", "Year", "Number"]
    ]
    .drop_duplicates()
)

related = (
    eli_scraper
    ._related_documents(df)
)

all_docs = (
    pd.concat(
        [main, related],
        ignore_index=True,
    )
    .dropna()
    .drop_duplicates()
)


tasks = [
    (
        str(row["Type"]),
        int(row["Year"]),
        int(row["Number"]),
    )
    for _, row in all_docs.iterrows()
]


print()
print("=" * 120)
print("WORKLIST")
print("=" * 120)

print(
    "RTS rows :",
    len(df),
)

print(
    "Stage2 tuples :",
    len(tasks),
)

print(
    "Unique tuples :",
    len(set(tasks)),
)


# =============================================================================
# IDENTITÉ CELEX DEMANDÉE
# =============================================================================

TYPE_TO_CODE = {
    "regulation": "R",
    "directive": "L",
    "decision": "D",
}


def tuple_to_celex(
    doc_tuple,
):

    doc_type, year, number = doc_tuple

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


# =============================================================================
# NORMALISATION id_local -> ACTE BASE
# =============================================================================

def id_local_to_base_celex(
    value: str | None,
):

    if not value:
        return None

    value = str(value).strip().upper()

    # Exemples :
    # 32024R3117
    # 02024R3117-20251229

    match = re.match(
        r"^[03](\d{4})([RLD])0*(\d+)",
        value,
    )

    if not match:
        return None

    year = int(match.group(1))
    code = match.group(2)
    number = int(match.group(3))

    return (
        f"3{year:04d}"
        f"{code}"
        f"{number:04d}"
    )


# =============================================================================
# RÉSOLUTION D'UNE TÂCHE
# =============================================================================

def resolve_task(
    doc_tuple,
):

    requested_celex = tuple_to_celex(
        doc_tuple
    )

    started = time.time()

    session = eli_scraper.build_session(
        proxies=None
    )

    try:

        try:

            eli_url = eli_scraper.find_eli(
                doc_tuple[0],
                doc_tuple[1],
                doc_tuple[2],
                proxies=None,
                session=session,
            )

        except Exception as exc:

            return {
                "tuple": doc_tuple,
                "requested_celex": requested_celex,
                "eli_url": None,
                "id_local": None,
                "target_base_celex": None,
                "identity_match": False,
                "status": "FIND_ELI_EXCEPTION",
                "error": repr(exc),
                "elapsed": time.time() - started,
            }


        if not eli_url:

            return {
                "tuple": doc_tuple,
                "requested_celex": requested_celex,
                "eli_url": None,
                "id_local": None,
                "target_base_celex": None,
                "identity_match": False,
                "status": "ELI_NOT_FOUND",
                "error": None,
                "elapsed": time.time() - started,
            }


        try:

            response = session.get(
                eli_url,
                timeout=config.REQUEST_TIMEOUT,
                headers={
                    "Accept":
                        "text/html,"
                        "application/xhtml+xml,"
                        "*/*;q=0.8"
                },
            )

            response.raise_for_status()

        except Exception as exc:

            return {
                "tuple": doc_tuple,
                "requested_celex": requested_celex,
                "eli_url": eli_url,
                "id_local": None,
                "target_base_celex": None,
                "identity_match": False,
                "status": "ELI_PAGE_EXCEPTION",
                "error": repr(exc),
                "elapsed": time.time() - started,
            }


        soup = BeautifulSoup(
            response.text,
            "lxml",
        )


        try:

            id_local = (
                eli_scraper
                ._extract_celex_from_eli_page(
                    soup
                )
            )

        except Exception as exc:

            return {
                "tuple": doc_tuple,
                "requested_celex": requested_celex,
                "eli_url": eli_url,
                "id_local": None,
                "target_base_celex": None,
                "identity_match": False,
                "status": "ID_LOCAL_EXCEPTION",
                "error": repr(exc),
                "elapsed": time.time() - started,
            }


        target_base = (
            id_local_to_base_celex(
                id_local
            )
        )


        return {
            "tuple": doc_tuple,
            "requested_celex": requested_celex,
            "eli_url": eli_url,
            "id_local": id_local,
            "target_base_celex": target_base,
            "identity_match": (
                requested_celex
                == target_base
            ),
            "status": (
                "OK"
                if id_local
                else "ID_LOCAL_NONE"
            ),
            "error": None,
            "elapsed": time.time() - started,
        }

    finally:

        session.close()


# =============================================================================
# EXÉCUTION PARALLÈLE
# =============================================================================

print()
print("=" * 120)
print("RÉSOLUTION")
print("=" * 120)


results = []


with ThreadPoolExecutor(
    max_workers=WORKERS
) as executor:

    futures = {
        executor.submit(
            resolve_task,
            task,
        ): task
        for task in tasks
    }


    for index, future in enumerate(
        as_completed(futures),
        start=1,
    ):

        result = future.result()

        results.append(
            result
        )

        if (
            index % 25 == 0
            or index == len(tasks)
        ):

            print(
                f"{index}/{len(tasks)}"
            )


# =============================================================================
# GROUPES PAR id_local PHYSIQUE
# =============================================================================

by_id_local = defaultdict(
    list
)


for item in results:

    if item["id_local"]:

        by_id_local[
            item["id_local"]
        ].append(
            item
        )


physical_collisions = {
    target: items
    for target, items in by_id_local.items()
    if len(items) > 1
}


print()
print("=" * 120)
print("COLLISIONS EXACTES DE DOSSIER id_local")
print("=" * 120)

print(
    "Nombre de targets id_local partagées :",
    len(physical_collisions),
)


for target, items in sorted(
    physical_collisions.items()
):

    print()
    print("-" * 120)
    print(
        "TARGET PHYSIQUE :",
        target,
    )

    print(
        "Nombre tâches :",
        len(items),
    )

    for item in items:

        print(
            "  requested=",
            item["requested_celex"],
            "| tuple=",
            item["tuple"],
            "| ELI=",
            item["eli_url"],
            "| identity_match=",
            item["identity_match"],
        )


# =============================================================================
# GROUPES PAR ACTE BASE
# =============================================================================

by_base = defaultdict(
    list
)


for item in results:

    if item["target_base_celex"]:

        by_base[
            item["target_base_celex"]
        ].append(
            item
        )


base_collisions = {
    target: items
    for target, items in by_base.items()
    if len(items) > 1
}


print()
print("=" * 120)
print("CONVERGENCES VERS LE MÊME ACTE BASE")
print("=" * 120)

print(
    "Nombre actes base avec >1 tâche :",
    len(base_collisions),
)


for target, items in sorted(
    base_collisions.items()
):

    print()
    print("-" * 120)
    print(
        "BASE TARGET :",
        target,
    )

    for item in items:

        print(
            "  requested=",
            item["requested_celex"],
            "| id_local=",
            item["id_local"],
            "| ELI=",
            item["eli_url"],
            "| identity_match=",
            item["identity_match"],
        )


# =============================================================================
# CAS 3117 / 2338
# =============================================================================

SPECIAL = {
    "32024R3117",
    "32025R2338",
}


print()
print("=" * 120)
print("CAS SPÉCIAUX 32024R3117 / 32025R2338")
print("=" * 120)


for special in sorted(
    SPECIAL
):

    print()
    print("-" * 120)
    print(
        "TARGET :",
        special,
    )

    matches = [
        item
        for item in results
        if (
            item["requested_celex"]
            == special
            or item["target_base_celex"]
            == special
            or (
                item["id_local"]
                and special[1:]
                in item["id_local"]
            )
        )
    ]


    print(
        "Nombre de mappings :",
        len(matches),
    )


    for item in matches:

        print(
            "requested=",
            item["requested_celex"],
            "| tuple=",
            item["tuple"],
            "| ELI=",
            item["eli_url"],
            "| id_local=",
            item["id_local"],
            "| target_base=",
            item["target_base_celex"],
            "| identity_match=",
            item["identity_match"],
            "| status=",
            item["status"],
        )


# =============================================================================
# MISMATCH IDENTITÉ
# =============================================================================

mismatches = [
    item
    for item in results
    if (
        item["status"] == "OK"
        and not item["identity_match"]
    )
]


print()
print("=" * 120)
print("MISMATCHES requested CELEX -> target réel")
print("=" * 120)

print(
    "Nombre :",
    len(mismatches),
)


for item in sorted(
    mismatches,
    key=lambda x: (
        x["requested_celex"] or ""
    ),
):

    print(
        item["requested_celex"],
        "->",
        item["target_base_celex"],
        "| id_local=",
        item["id_local"],
        "| ELI=",
        item["eli_url"],
    )


# =============================================================================
# ÉCHECS DE RÉSOLUTION
# =============================================================================

failures = [
    item
    for item in results
    if item["status"] != "OK"
]


print()
print("=" * 120)
print("ÉCHECS")
print("=" * 120)

print(
    "Nombre :",
    len(failures),
)


for item in failures:

    print(
        item["requested_celex"],
        "|",
        item["status"],
        "|",
        item["error"],
    )


# =============================================================================
# CSV COMPLET
# =============================================================================

csv_path = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_21e4_mapping.csv"
)


pd.DataFrame(
    [
        {
            "requested_celex":
                item["requested_celex"],
            "doc_type":
                item["tuple"][0],
            "year":
                item["tuple"][1],
            "number":
                item["tuple"][2],
            "eli_url":
                item["eli_url"],
            "id_local":
                item["id_local"],
            "target_base_celex":
                item["target_base_celex"],
            "identity_match":
                item["identity_match"],
            "status":
                item["status"],
            "error":
                item["error"],
            "elapsed":
                round(
                    item["elapsed"],
                    3,
                ),
        }
        for item in results
    ]
).sort_values(
    by=[
        "requested_celex",
    ]
).to_csv(
    csv_path,
    index=False,
    encoding="utf-8-sig",
)


# =============================================================================
# SYNTHÈSE
# =============================================================================

successes = [
    item
    for item in results
    if item["status"] == "OK"
]


print()
print("=" * 120)
print("SYNTHÈSE TEST 21e4")
print("=" * 120)

print(
    "stage2_tasks :",
    len(tasks),
)

print(
    "resolved_with_id_local :",
    len(successes),
)

print(
    "failures :",
    len(failures),
)

print(
    "identity_mismatches :",
    len(mismatches),
)

print(
    "exact_physical_target_collisions :",
    len(physical_collisions),
)

print(
    "base_identity_collisions :",
    len(base_collisions),
)

print(
    "mapping_csv :",
    csv_path,
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)