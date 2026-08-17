from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import sys
import time

from bs4 import BeautifulSoup


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules import eli_scraper


REFERENCE_DATE = "2026-08-14"

CASES = [
    ("Regulation", 2022, 2060, "32022R2060"),
    ("Regulation", 2016, 99,   "32016R0099"),
    ("Regulation", 2022, 1210, "32022R1210"),
    ("Regulation", 2016, 98,   "32016R0098"),
    ("Regulation", 2021, 931,  "32021R0931"),
]

REPEAT_FIND_ELI = 5


print("=" * 120)
print("TEST 21c3 — DIAGNOSTIC DES ELI RETOURNANT UN AUTRE ACTE")
print("=" * 120)

print()
print("ELI_BASE_URL   :", config.ELI_BASE_URL)
print("REFERENCE_DATE :", REFERENCE_DATE)


# =============================================================================
# HELPERS
# =============================================================================

def parse_eli_identity(url: str):
    match = re.search(
        r"/eli/([^/]+)/(\d{4})/(\d+)",
        str(url),
        re.IGNORECASE,
    )

    if not match:
        return None

    return {
        "family": match.group(1),
        "year": int(match.group(2)),
        "number": int(match.group(3)),
    }


def identity_matches(
    url: str,
    expected_year: int,
    expected_number: int,
) -> bool:

    identity = parse_eli_identity(url)

    if identity is None:
        return False

    return (
        identity["year"] == expected_year
        and
        identity["number"] == expected_number
    )


# =============================================================================
# CANDIDATE PAGES
# =============================================================================

all_candidate_results = {}


for doc_type, year, number, celex in CASES:

    print()
    print("=" * 120)
    print("CAS :", celex, "-", doc_type, year, number)
    print("=" * 120)

    candidates = eli_scraper._eli_candidates(
        doc_type
    )

    print(
        "Candidates runtime :",
        candidates,
    )

    case_results = []

    session = eli_scraper.build_session(
        proxies=None
    )

    try:

        for eli_type in candidates:

            url = (
                f"{config.ELI_BASE_URL}/"
                f"{eli_type}/"
                f"{year}/"
                f"{number}/"
                f"{REFERENCE_DATE}"
            )

            print()
            print("-" * 120)
            print("REQUEST :", url)

            try:

                response = session.get(
                    url,
                    timeout=config.REQUEST_TIMEOUT,
                    headers={
                        "Accept":
                        "text/html,application/xhtml+xml,*/*;q=0.8"
                    },
                )

                print(
                    "STATUS :",
                    response.status_code,
                )

                print(
                    "FINAL URL :",
                    response.url,
                )

                print(
                    "REDIRECTS :",
                    [
                        (
                            item.status_code,
                            item.url,
                            item.headers.get("Location"),
                        )
                        for item in response.history
                    ],
                )

                print(
                    "CONTENT-TYPE :",
                    response.headers.get(
                        "Content-Type"
                    ),
                )

                if response.status_code != 200:

                    case_results.append(
                        {
                            "candidate": eli_type,
                            "request_url": url,
                            "status": response.status_code,
                            "final_url": response.url,
                            "resources": [],
                        }
                    )

                    continue


                soup = BeautifulSoup(
                    response.text,
                    "lxml",
                )

                resources = (
                    eli_scraper
                    ._legal_resources(
                        soup
                    )
                )


                print(
                    "LegalResource count :",
                    len(resources),
                )


                exact = []

                wrong = []


                for position, resource in enumerate(
                    resources,
                    start=1,
                ):

                    matches = identity_matches(
                        resource,
                        year,
                        number,
                    )

                    if matches:
                        exact.append(resource)
                    else:
                        wrong.append(resource)

                    print(
                        f"  [{position}]",
                        resource,
                        "| identity=",
                        parse_eli_identity(resource),
                        "| MATCH_REQUEST=",
                        matches,
                    )


                print(
                    "Exact identity resources :",
                    len(exact),
                )

                print(
                    "Wrong identity resources :",
                    len(wrong),
                )


                case_results.append(
                    {
                        "candidate": eli_type,
                        "request_url": url,
                        "status": response.status_code,
                        "final_url": response.url,
                        "resources": resources,
                        "exact": exact,
                        "wrong": wrong,
                    }
                )


            except Exception as exc:

                print(
                    "REQUEST ERROR :",
                    repr(exc),
                )

                case_results.append(
                    {
                        "candidate": eli_type,
                        "request_url": url,
                        "error": repr(exc),
                        "resources": [],
                    }
                )

    finally:

        session.close()


    all_candidate_results[
        celex
    ] = case_results


# =============================================================================
# REPETITION DU VRAI find_eli()
# =============================================================================

print()
print("=" * 120)
print("RÉPÉTITION DU VRAI find_eli()")
print("=" * 120)


repeat_results = {}


for doc_type, year, number, celex in CASES:

    print()
    print("-" * 120)
    print("CAS :", celex)

    results = []


    for iteration in range(
        1,
        REPEAT_FIND_ELI + 1,
    ):

        started = time.time()

        try:

            result = eli_scraper.find_eli(
                doc_type,
                year,
                number,
                reference_date=REFERENCE_DATE,
            )

            error = None

        except Exception as exc:

            result = None
            error = repr(exc)


        elapsed = time.time() - started


        matches = (
            identity_matches(
                result,
                year,
                number,
            )
            if result
            else False
        )


        print(
            f"RUN {iteration}:",
            result,
            "| MATCH_REQUEST=",
            matches,
            "| elapsed=",
            round(elapsed, 3),
            "| error=",
            error,
        )


        results.append(
            result
        )


    repeat_results[
        celex
    ] = results


# =============================================================================
# SYNTHÈSE PAR CAS
# =============================================================================

print()
print("=" * 120)
print("SYNTHÈSE PAR CAS")
print("=" * 120)


for doc_type, year, number, celex in CASES:

    print()
    print(celex)


    pages = all_candidate_results[
        celex
    ]


    total_resources = sum(
        len(
            page.get(
                "resources",
                [],
            )
        )
        for page in pages
    )


    exact_resources = {
        resource
        for page in pages
        for resource in page.get(
            "resources",
            []
        )
        if identity_matches(
            resource,
            year,
            number,
        )
    }


    wrong_resources = {
        resource
        for page in pages
        for resource in page.get(
            "resources",
            []
        )
        if not identity_matches(
            resource,
            year,
            number,
        )
    }


    selections = repeat_results[
        celex
    ]


    selection_counter = Counter(
        selections
    )


    correct_selections = sum(
        1
        for value in selections
        if (
            value
            and identity_matches(
                value,
                year,
                number,
            )
        )
    )


    wrong_selections = sum(
        1
        for value in selections
        if (
            value
            and not identity_matches(
                value,
                year,
                number,
            )
        )
    )


    none_selections = sum(
        value is None
        for value in selections
    )


    print(
        "candidate_resource_occurrences :",
        total_resources,
    )

    print(
        "unique_exact_resources :",
        len(exact_resources),
    )

    for value in sorted(
        exact_resources
    ):
        print(
            "  EXACT :",
            value,
        )


    print(
        "unique_wrong_resources :",
        len(wrong_resources),
    )

    for value in sorted(
        wrong_resources
    ):
        print(
            "  WRONG :",
            value,
        )


    print(
        "find_eli selections :",
        dict(selection_counter),
    )

    print(
        "correct selections :",
        correct_selections,
    )

    print(
        "wrong selections :",
        wrong_selections,
    )

    print(
        "None selections :",
        none_selections,
    )


# =============================================================================
# GLOBAL
# =============================================================================

global_correct = 0
global_wrong = 0
global_none = 0


for doc_type, year, number, celex in CASES:

    for result in repeat_results[
        celex
    ]:

        if result is None:

            global_none += 1

        elif identity_matches(
            result,
            year,
            number,
        ):

            global_correct += 1

        else:

            global_wrong += 1


print()
print("=" * 120)
print("SYNTHÈSE TEST 21c3")
print("=" * 120)

print(
    "cases :",
    len(CASES),
)

print(
    "find_eli_calls :",
    len(CASES)
    * REPEAT_FIND_ELI,
)

print(
    "correct_selections :",
    global_correct,
)

print(
    "wrong_selections :",
    global_wrong,
)

print(
    "none_selections :",
    global_none,
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)