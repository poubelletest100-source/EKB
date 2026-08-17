from pathlib import Path
import sys

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19m — COMPARAISON reference_date FOURNIE VS None")
print("=" * 120)


class FakeResponse:

    def __init__(self, status_code=404):
        self.status_code = status_code
        self.text = ""

    def raise_for_status(self):

        if self.status_code >= 400:
            raise requests.HTTPError(
                f"HTTP {self.status_code}"
            )


class FakeSession:

    def __init__(self):
        self.calls = []

    def get(
        self,
        url,
        *args,
        **kwargs,
    ):
        self.calls.append(
            str(url)
        )

        return FakeResponse(
            404
        )

    def close(self):
        pass


def execute_case(
    name,
    reference_date,
):

    print()
    print("=" * 120)
    print(name)
    print("=" * 120)

    session = FakeSession()

    result = eli_scraper.find_eli(
        "Regulation",
        2013,
        575,
        proxies={},
        max_recursion=3,
        recursion_depth=0,
        reference_date=reference_date,
        session=session,
    )

    print(
        "reference_date :",
        reference_date,
    )

    print(
        "Retour :",
        result,
    )

    print(
        "Nombre appels :",
        len(session.calls),
    )

    for index, url in enumerate(
        session.calls,
        start=1,
    ):
        print(
            index,
            url,
        )

    return {
        "result": result,
        "calls": session.calls,
    }


dated = execute_case(
    "CAS DATE FOURNIE",
    "2026-08-14",
)


undated = execute_case(
    "CAS reference_date=None",
    None,
)


print()
print("=" * 120)
print("COMPARAISON")
print("=" * 120)


dated_calls = dated[
    "calls"
]

undated_calls = undated[
    "calls"
]


print(
    "URLs différentes entre les deux modes :",
    dated_calls != undated_calls,
)


print(
    "Le mode daté contient /2026-08-14 :",
    all(
        "/2026-08-14"
        in url
        for url in dated_calls
    )
    if dated_calls
    else False,
)


print(
    "Le mode None contient encore /2026-08-14 :",
    any(
        "/2026-08-14"
        in url
        for url in undated_calls
    ),
)


print(
    "Le mode None produit des URLs non datées :",
    any(
        url.endswith(
            "/575"
        )
        for url in undated_calls
    ),
)


print()
print("=" * 120)
print("ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)


print(
    "reference_date influence les URLs :",
    dated_calls != undated_calls,
)


print(
    "reference_date=None active un mode non daté :",
    (
        len(undated_calls) > 0
        and
        any(
            url.endswith(
                "/575"
            )
            for url in undated_calls
        )
    ),
)


print(
    "Même nombre de variantes testées :",
    len(dated_calls)
    == len(undated_calls),
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)