from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import inspect
import re
import sys
import time

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules import eli_scraper


LOG_PATH = PROJECT_ROOT / "full_run_20260814_output.txt"

REFERENCE_DATE = "2026-08-14"

MAX_WORKERS = 8
TIMEOUT = 15


print("=" * 120)
print("TEST 21c — CLASSIFICATION EXHAUSTIVE DES `ELI introuvable`")
print("=" * 120)


# =============================================================================
# SOURCE RUNTIME
# =============================================================================

print()
print("=" * 120)
print("SOURCE RUNTIME find_eli()")
print("=" * 120)

print(
    "Signature :",
    inspect.signature(
        eli_scraper.find_eli
    ),
)

print(
    inspect.getsource(
        eli_scraper.find_eli
    )
)


# =============================================================================
# EXTRACTION DES 198 CAS DU LOG
# =============================================================================

log_text = LOG_PATH.read_text(
    encoding="utf-8",
    errors="replace",
)


pattern = re.compile(
    r"\[eli_scraper\] ELI introuvable : "
    r"([^/\r\n]+)/(\d{4})/(\d+)"
)


raw_cases = pattern.findall(
    log_text
)


print()
print("=" * 120)
print("CAS EXTRAITS DU LOG")
print("=" * 120)

print(
    "Occurrences :",
    len(raw_cases),
)


cases = []

seen = set()


for doc_type, year, number in raw_cases:

    key = (
        doc_type.strip(),
        int(year),
        int(number),
    )

    if key in seen:
        continue

    seen.add(key)

    cases.append(key)


print(
    "Cas uniques :",
    len(cases),
)


type_counter = Counter(
    case[0]
    for case in cases
)


print()
print("Répartition type :")

for key, value in sorted(
    type_counter.items()
):
    print(
        key,
        ":",
        value,
    )


# =============================================================================
# CONSTRUCTION CELEX
# =============================================================================

TYPE_TO_CODE = {
    "Regulation": "R",
    "Directive": "L",
    "Decision": "D",
}


def make_celex(
    doc_type: str,
    year: int,
    number: int,
) -> str | None:

    code = TYPE_TO_CODE.get(
        doc_type
    )

    if code is None:
        return None

    return (
        f"3{year:04d}"
        f"{code}"
        f"{number:04d}"
    )


# =============================================================================
# CANDIDATS ELI
# =============================================================================

def eli_families(
    doc_type: str,
) -> list[str]:

    if doc_type == "Regulation":
        return [
            "reg",
            "reg_del",
            "reg_impl",
        ]

    if doc_type == "Directive":
        return [
            "dir",
            "dir_del",
            "dir_impl",
        ]

    if doc_type == "Decision":
        return [
            "dec",
            "dec_del",
            "dec_impl",
        ]

    return []


def candidate_urls(
    doc_type: str,
    year: int,
    number: int,
) -> dict[str, str]:

    result = {}

    for family in eli_families(
        doc_type
    ):

        base = (
            "http://data.europa.eu/eli/"
            f"{family}/{year}/{number}"
        )

        result[
            f"{family}:dated"
        ] = (
            f"{base}/{REFERENCE_DATE}"
        )

        result[
            f"{family}:oj"
        ] = (
            f"{base}/oj"
        )

        result[
            f"{family}:base"
        ] = base

    return result


# =============================================================================
# HTTP DIAGNOSTIC
# =============================================================================

def probe_url(
    url: str,
) -> dict:

    session = requests.Session()

    session.headers.update(
        {
            "User-Agent":
                "Mozilla/5.0 EKB-rpc-diagnostic/21c",
            "Accept":
                "text/html,application/xhtml+xml,"
                "application/xml;q=0.9,*/*;q=0.8",
        }
    )

    started = time.time()

    try:

        response = session.get(
            url,
            timeout=TIMEOUT,
            allow_redirects=True,
        )

        elapsed = (
            time.time()
            - started
        )

        text = response.text[:5000]

        legal_resource = (
            "eli:LegalResource"
            in text
        )

        return {
            "ok": (
                response.status_code
                == 200
            ),
            "status": (
                response.status_code
            ),
            "final_url": (
                response.url
            ),
            "legal_resource": (
                legal_resource
            ),
            "content_type": (
                response.headers.get(
                    "Content-Type",
                    "",
                )
            ),
            "elapsed": (
                elapsed
            ),
            "error": None,
        }

    except Exception as exc:

        return {
            "ok": False,
            "status": None,
            "final_url": None,
            "legal_resource": False,
            "content_type": None,
            "elapsed": (
                time.time()
                - started
            ),
            "error": repr(
                exc
            ),
        }

    finally:
        session.close()


# =============================================================================
# JOBS
# =============================================================================

jobs = []


for doc_type, year, number in cases:

    celex = make_celex(
        doc_type,
        year,
        number,
    )

    for candidate_kind, url in (
        candidate_urls(
            doc_type,
            year,
            number,
        ).items()
    ):

        jobs.append(
            {
                "doc_type": doc_type,
                "year": year,
                "number": number,
                "celex": celex,
                "kind": candidate_kind,
                "url": url,
            }
        )


print()
print("=" * 120)
print("PROBES")
print("=" * 120)

print(
    "Nombre de requêtes :",
    len(jobs),
)

print(
    "Workers :",
    MAX_WORKERS,
)


results = []


with ThreadPoolExecutor(
    max_workers=MAX_WORKERS
) as executor:

    future_map = {
        executor.submit(
            probe_url,
            job["url"],
        ): job
        for job in jobs
    }

    for index, future in enumerate(
        as_completed(
            future_map
        ),
        start=1,
    ):

        job = future_map[
            future
        ]

        result = future.result()

        results.append(
            {
                **job,
                **result,
            }
        )

        if (
            index % 100 == 0
            or index == len(jobs)
        ):
            print(
                f"{index}/{len(jobs)}"
            )


# =============================================================================
# INDEX PAR ACTE
# =============================================================================

by_case = {}


for result in results:

    key = (
        result["doc_type"],
        result["year"],
        result["number"],
    )

    by_case.setdefault(
        key,
        []
    ).append(
        result
    )


# =============================================================================
# CLASSIFICATION
# =============================================================================

classifications = []


for case in cases:

    doc_type, year, number = case

    probes = by_case.get(
        case,
        [],
    )


    dated_good = [
        item
        for item in probes
        if (
            item["kind"].endswith(
                ":dated"
            )
            and item["ok"]
            and item["legal_resource"]
        )
    ]


    oj_good = [
        item
        for item in probes
        if (
            item["kind"].endswith(
                ":oj"
            )
            and item["ok"]
            and item["legal_resource"]
        )
    ]


    base_good = [
        item
        for item in probes
        if (
            item["kind"].endswith(
                ":base"
            )
            and item["ok"]
            and item["legal_resource"]
        )
    ]


    any_http_200 = [
        item
        for item in probes
        if item["ok"]
    ]


    network_errors = [
        item
        for item in probes
        if item["error"]
    ]


    if dated_good:

        category = (
            "DATED_NOW_AVAILABLE"
        )

    elif oj_good:

        category = (
            "OJ_AVAILABLE_BUT_DATED_MISSING"
        )

    elif base_good:

        category = (
            "BASE_AVAILABLE_BUT_DATED_OJ_MISSING"
        )

    elif any_http_200:

        category = (
            "HTTP200_WITHOUT_LEGALRESOURCE"
        )

    elif network_errors:

        category = (
            "NETWORK_OR_TRANSPORT_ERRORS"
        )

    else:

        category = (
            "NO_CANDIDATE_FOUND"
        )


    classifications.append(
        {
            "doc_type": doc_type,
            "year": year,
            "number": number,
            "celex": make_celex(
                doc_type,
                year,
                number,
            ),
            "category": category,
            "dated_good": dated_good,
            "oj_good": oj_good,
            "base_good": base_good,
            "http_200_count": len(
                any_http_200
            ),
            "network_error_count": len(
                network_errors
            ),
        }
    )


# =============================================================================
# SYNTHESE
# =============================================================================

classification_counter = Counter(
    item["category"]
    for item in classifications
)


print()
print("=" * 120)
print("SYNTHÈSE CLASSIFICATION")
print("=" * 120)


for category, count in (
    classification_counter
    .most_common()
):

    print(
        category,
        ":",
        count,
    )


# =============================================================================
# CAS OJ DISPONIBLE
# =============================================================================

print()
print("=" * 120)
print("CAS `/oj` DISPONIBLE MAIS VERSION DATÉE ABSENTE")
print("=" * 120)


oj_cases = [
    item
    for item in classifications
    if item["category"]
    == "OJ_AVAILABLE_BUT_DATED_MISSING"
]


print(
    "Nombre :",
    len(oj_cases),
)


for item in oj_cases:

    urls = [
        probe["url"]
        for probe in item["oj_good"]
    ]

    print(
        item["celex"],
        "|",
        item["doc_type"],
        item["year"],
        item["number"],
        "|",
        urls,
    )


# =============================================================================
# BASE SEULEMENT
# =============================================================================

print()
print("=" * 120)
print("CAS BASE ELI DISPONIBLE")
print("=" * 120)


base_cases = [
    item
    for item in classifications
    if item["category"]
    == "BASE_AVAILABLE_BUT_DATED_OJ_MISSING"
]


print(
    "Nombre :",
    len(base_cases),
)


for item in base_cases:

    urls = [
        probe["url"]
        for probe in item["base_good"]
    ]

    print(
        item["celex"],
        "|",
        urls,
    )


# =============================================================================
# DATED DEVENUS DISPONIBLES
# =============================================================================

print()
print("=" * 120)
print("CAS DATÉS MAINTENANT DISPONIBLES")
print("=" * 120)


dated_cases = [
    item
    for item in classifications
    if item["category"]
    == "DATED_NOW_AVAILABLE"
]


print(
    "Nombre :",
    len(dated_cases),
)


for item in dated_cases:

    print(
        item["celex"],
        "|",
        [
            probe["url"]
            for probe
            in item["dated_good"]
        ],
    )


# =============================================================================
# AUCUN CANDIDAT
# =============================================================================

print()
print("=" * 120)
print("CAS SANS CANDIDAT ELI TROUVÉ")
print("=" * 120)


none_cases = [
    item
    for item in classifications
    if item["category"]
    == "NO_CANDIDATE_FOUND"
]


print(
    "Nombre :",
    len(none_cases),
)


for item in none_cases:

    print(
        item["celex"],
        "|",
        item["doc_type"],
        item["year"],
        item["number"],
    )


# =============================================================================
# HTTP200 SANS LEGALRESOURCE
# =============================================================================

print()
print("=" * 120)
print("HTTP 200 MAIS AUCUN LegalResource")
print("=" * 120)


weird_cases = [
    item
    for item in classifications
    if item["category"]
    == "HTTP200_WITHOUT_LEGALRESOURCE"
]


print(
    "Nombre :",
    len(weird_cases),
)


for item in weird_cases:

    print(
        item["celex"],
        "| HTTP200=",
        item["http_200_count"],
    )


# =============================================================================
# ERREURS RÉSEAU
# =============================================================================

print()
print("=" * 120)
print("CAS AVEC ERREURS RÉSEAU")
print("=" * 120)


network_cases = [
    item
    for item in classifications
    if item["category"]
    == "NETWORK_OR_TRANSPORT_ERRORS"
]


print(
    "Nombre :",
    len(network_cases),
)


for item in network_cases:

    print(
        item["celex"],
        "| errors=",
        item["network_error_count"],
    )


# =============================================================================
# TOTAL
# =============================================================================

print()
print("=" * 120)
print("SYNTHÈSE TEST 21c")
print("=" * 120)

print(
    "eli_not_found_log_occurrences :",
    len(raw_cases),
)

print(
    "eli_not_found_unique_cases :",
    len(cases),
)

print(
    "probe_requests :",
    len(jobs),
)

print(
    "classified_cases :",
    len(classifications),
)

print(
    "classification_total :",
    sum(
        classification_counter.values()
    ),
)


for category in sorted(
    classification_counter
):

    print(
        category,
        ":",
        classification_counter[
            category
        ],
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)