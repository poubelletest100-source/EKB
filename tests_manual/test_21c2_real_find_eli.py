from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import re
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules import eli_scraper


LOG_PATH = PROJECT_ROOT / "full_run_20260814_output.txt"

REFERENCE_DATE = "2026-08-14"
PARALLEL_WORKERS = 16


print("=" * 120)
print("TEST 21c2 — VRAI find_eli() SUR LES 198 ECHECS DU RUN GLOBAL")
print("=" * 120)

print()
print("ELI_BASE_URL runtime :", config.ELI_BASE_URL)
print("REFERENCE_DATE       :", REFERENCE_DATE)
print("Workers parallèle    :", PARALLEL_WORKERS)


# =============================================================================
# EXTRACTION DES 198 CAS
# =============================================================================

log_text = LOG_PATH.read_text(
    encoding="utf-8",
    errors="replace",
)

pattern = re.compile(
    r"\[eli_scraper\] ELI introuvable : "
    r"([^/\r\n]+)/(\d{4})/(\d+)"
)

raw_cases = pattern.findall(log_text)

cases = []
seen = set()

for doc_type, year, number in raw_cases:

    key = (
        doc_type.strip(),
        int(year),
        int(number),
    )

    if key not in seen:
        seen.add(key)
        cases.append(key)


print()
print("=" * 120)
print("CAS")
print("=" * 120)

print("Occurrences log :", len(raw_cases))
print("Cas uniques     :", len(cases))

print(
    "Types :",
    dict(
        Counter(
            case[0]
            for case in cases
        )
    ),
)


# =============================================================================
# CELEX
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
) -> str:

    code = TYPE_TO_CODE.get(
        doc_type,
        "?",
    )

    return (
        f"3{year:04d}"
        f"{code}"
        f"{number:04d}"
    )


# =============================================================================
# APPEL VRAI RUNTIME
# =============================================================================

def call_find_eli(case):

    doc_type, year, number = case

    started = time.time()

    error = None
    result = None

    try:

        result = eli_scraper.find_eli(
            doc_type,
            year,
            number,
            reference_date=REFERENCE_DATE,
        )

    except Exception as exc:

        error = repr(exc)

    elapsed = time.time() - started

    return {
        "case": case,
        "celex": make_celex(
            doc_type,
            year,
            number,
        ),
        "result": result,
        "error": error,
        "elapsed": elapsed,
    }


# =============================================================================
# SEQUENTIEL
# =============================================================================

print()
print("=" * 120)
print("RUN SEQUENTIEL")
print("=" * 120)

sequential = []

started = time.time()

for index, case in enumerate(
    cases,
    start=1,
):

    result = call_find_eli(case)

    sequential.append(result)

    if (
        index % 25 == 0
        or index == len(cases)
    ):

        print(
            f"{index}/{len(cases)}"
        )

seq_duration = time.time() - started


# =============================================================================
# PARALLELE
# =============================================================================

print()
print("=" * 120)
print("RUN PARALLELE")
print("=" * 120)

parallel = []

started = time.time()

with ThreadPoolExecutor(
    max_workers=PARALLEL_WORKERS
) as executor:

    futures = {
        executor.submit(
            call_find_eli,
            case,
        ): case
        for case in cases
    }

    for index, future in enumerate(
        as_completed(futures),
        start=1,
    ):

        parallel.append(
            future.result()
        )

        if (
            index % 25 == 0
            or index == len(cases)
        ):

            print(
                f"{index}/{len(cases)}"
            )

parallel_duration = (
    time.time()
    - started
)


# =============================================================================
# INDEX
# =============================================================================

seq_by_case = {
    item["case"]: item
    for item in sequential
}

par_by_case = {
    item["case"]: item
    for item in parallel
}


# =============================================================================
# CLASSIFICATION
# =============================================================================

both_success = []
seq_only = []
parallel_only = []
both_fail = []
different_eli = []
errors = []


for case in cases:

    seq = seq_by_case[case]
    par = par_by_case[case]

    seq_ok = bool(seq["result"])
    par_ok = bool(par["result"])

    if seq["error"] or par["error"]:

        errors.append(
            (
                case,
                seq["error"],
                par["error"],
            )
        )


    if seq_ok and par_ok:

        both_success.append(case)

        if (
            seq["result"]
            != par["result"]
        ):

            different_eli.append(
                (
                    case,
                    seq["result"],
                    par["result"],
                )
            )

    elif seq_ok:

        seq_only.append(case)

    elif par_ok:

        parallel_only.append(case)

    else:

        both_fail.append(case)


# =============================================================================
# DETAILS SUCCES
# =============================================================================

print()
print("=" * 120)
print("SUCCES DANS LES DEUX MODES")
print("=" * 120)

print(
    "Nombre :",
    len(both_success),
)

for case in both_success:

    seq = seq_by_case[case]
    par = par_by_case[case]

    print(
        seq["celex"],
        "| SEQ=",
        seq["result"],
        "| PAR=",
        par["result"],
    )


# =============================================================================
# SEQUENTIEL UNIQUEMENT
# =============================================================================

print()
print("=" * 120)
print("SUCCES SEQUENTIEL UNIQUEMENT")
print("=" * 120)

print(
    "Nombre :",
    len(seq_only),
)

for case in seq_only:

    item = seq_by_case[case]

    print(
        item["celex"],
        "|",
        item["result"],
    )


# =============================================================================
# PARALLELE UNIQUEMENT
# =============================================================================

print()
print("=" * 120)
print("SUCCES PARALLELE UNIQUEMENT")
print("=" * 120)

print(
    "Nombre :",
    len(parallel_only),
)

for case in parallel_only:

    item = par_by_case[case]

    print(
        item["celex"],
        "|",
        item["result"],
    )


# =============================================================================
# ECHECS DANS LES DEUX MODES
# =============================================================================

print()
print("=" * 120)
print("ECHECS DANS LES DEUX MODES")
print("=" * 120)

print(
    "Nombre :",
    len(both_fail),
)

for case in both_fail:

    print(
        make_celex(*case),
        "|",
        case[0],
        case[1],
        case[2],
    )


# =============================================================================
# DIFFERENCE DE RESSOURCE SELECTIONNEE
# =============================================================================

print()
print("=" * 120)
print("ELI DIFFERENTS ENTRE SEQUENTIEL ET PARALLELE")
print("=" * 120)

print(
    "Nombre :",
    len(different_eli),
)

for case, seq_eli, par_eli in different_eli:

    print(
        make_celex(*case),
        "| SEQ=",
        seq_eli,
        "| PAR=",
        par_eli,
    )


# =============================================================================
# EXCEPTIONS
# =============================================================================

print()
print("=" * 120)
print("EXCEPTIONS NON ABSORBEES")
print("=" * 120)

print(
    "Nombre :",
    len(errors),
)

for case, seq_error, par_error in errors:

    print(
        make_celex(*case),
        "| seq_error=",
        seq_error,
        "| par_error=",
        par_error,
    )


# =============================================================================
# SYNTHESE
# =============================================================================

seq_success_count = sum(
    bool(item["result"])
    for item in sequential
)

par_success_count = sum(
    bool(item["result"])
    for item in parallel
)


print()
print("=" * 120)
print("SYNTHESE TEST 21c2")
print("=" * 120)

print(
    "eli_base_url :",
    config.ELI_BASE_URL,
)

print(
    "reference_date :",
    REFERENCE_DATE,
)

print(
    "cases :",
    len(cases),
)

print(
    "sequential_success :",
    seq_success_count,
)

print(
    "sequential_failure :",
    len(cases)
    - seq_success_count,
)

print(
    "parallel_success :",
    par_success_count,
)

print(
    "parallel_failure :",
    len(cases)
    - par_success_count,
)

print(
    "both_success :",
    len(both_success),
)

print(
    "sequential_only_success :",
    len(seq_only),
)

print(
    "parallel_only_success :",
    len(parallel_only),
)

print(
    "both_failure :",
    len(both_fail),
)

print(
    "different_selected_eli :",
    len(different_eli),
)

print(
    "unhandled_exceptions :",
    len(errors),
)

print(
    "sequential_duration_seconds :",
    round(
        seq_duration,
        2,
    ),
)

print(
    "parallel_duration_seconds :",
    round(
        parallel_duration,
        2,
    ),
)


print()
print("=" * 120)

if (
    seq_success_count
    > par_success_count
):

    print(
        "INDICE : le mode parallèle obtient moins de résolutions "
        "que le mode séquentiel."
    )

elif (
    seq_success_count
    == par_success_count
):

    print(
        "INDICE : aucune perte quantitative liée au parallélisme "
        "n'est observée dans ce test."
    )

else:

    print(
        "INDICE : le parallèle obtient davantage de résultats ; "
        "les réponses semblent temporellement variables."
    )

print("=" * 120)
print("FIN")
print("=" * 120)