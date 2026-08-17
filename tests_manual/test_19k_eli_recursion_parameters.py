from pathlib import Path
import sys

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19k — PARAMETRES DE RECURSION find_eli")
print("=" * 120)


# =============================================================================
# FAKE HTTP
#
# Toutes les URLs ELI retournent 404.
# On mesure seulement les URLs réellement essayées.
# =============================================================================

class FakeResponse:

    def __init__(
        self,
        status_code=404,
    ):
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


# =============================================================================
# SCENARIOS
# =============================================================================

scenarios = [
    {
        "name": "DEFAULT_LIKE",
        "max_recursion": 3,
        "recursion_depth": 0,
    },
    {
        "name": "MAX_RECURSION_ZERO",
        "max_recursion": 0,
        "recursion_depth": 0,
    },
    {
        "name": "DEPTH_ALREADY_HIGH",
        "max_recursion": 3,
        "recursion_depth": 999,
    },
    {
        "name": "BOTH_EXTREME",
        "max_recursion": 0,
        "recursion_depth": 999,
    },
]


results = {}


for scenario in scenarios:

    print()
    print("=" * 120)
    print(scenario["name"])
    print("=" * 120)

    session = FakeSession()

    result = eli_scraper.find_eli(
        "Regulation",
        2013,
        575,
        proxies={},
        max_recursion=scenario[
            "max_recursion"
        ],
        recursion_depth=scenario[
            "recursion_depth"
        ],
        reference_date="2026-08-14",
        session=session,
    )

    results[
        scenario["name"]
    ] = {
        "result": result,
        "calls": list(
            session.calls
        ),
    }

    print(
        "Retour :",
        result,
    )

    print(
        "Nombre appels :",
        len(
            session.calls
        ),
    )

    for index, url in enumerate(
        session.calls,
        start=1,
    ):
        print(
            index,
            url,
        )


# =============================================================================
# COMPARAISON
# =============================================================================

print()
print("=" * 120)
print("COMPARAISON")
print("=" * 120)


baseline_calls = results[
    "DEFAULT_LIKE"
]["calls"]


for name, data in results.items():

    print()
    print(
        name,
    )

    print(
        "Même liste d'URLs que DEFAULT :",
        data[
            "calls"
        ]
        == baseline_calls,
    )

    print(
        "Même nombre d'appels :",
        len(
            data[
                "calls"
            ]
        )
        == len(
            baseline_calls
        ),
    )

    print(
        "Même résultat :",
        data[
            "result"
        ]
        == results[
            "DEFAULT_LIKE"
        ][
            "result"
        ],
    )


print()
print("=" * 120)
print("ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)


print(
    "max_recursion=0 ne bloque pas la recherche :",
    len(
        results[
            "MAX_RECURSION_ZERO"
        ][
            "calls"
        ]
    )
    > 0,
)


print(
    "recursion_depth=999 ne bloque pas la recherche :",
    len(
        results[
            "DEPTH_ALREADY_HIGH"
        ][
            "calls"
        ]
    )
    > 0,
)


print(
    "Tous les scénarios essaient les mêmes URLs :",
    all(
        data[
            "calls"
        ]
        == baseline_calls
        for data in results.values()
    ),
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)