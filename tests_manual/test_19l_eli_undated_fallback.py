from pathlib import Path
import sys

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19l — FALLBACK ELI NON DATE")
print("=" * 120)


DATED_URLS = {
    "https://eur-lex.europa.eu/eli/reg/2013/575/2026-08-14",
    "https://eur-lex.europa.eu/eli/reg_del/2013/575/2026-08-14",
    "https://eur-lex.europa.eu/eli/reg_impl/2013/575/2026-08-14",
}


UNDATED_URLS = {
    "https://eur-lex.europa.eu/eli/reg/2013/575",
    "https://eur-lex.europa.eu/eli/reg_del/2013/575",
    "https://eur-lex.europa.eu/eli/reg_impl/2013/575",
}


class FakeResponse:

    def __init__(
        self,
        status_code,
        url,
    ):
        self.status_code = status_code
        self.url = url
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

        url = str(url)

        self.calls.append(url)

        # Toutes les variantes datées échouent.
        if url in DATED_URLS:
            return FakeResponse(
                404,
                url,
            )

        # Si find_eli tente un fallback non daté,
        # celui-ci serait disponible.
        if url in UNDATED_URLS:
            return FakeResponse(
                200,
                url,
            )

        raise AssertionError(
            f"URL inattendue : {url}"
        )

    def close(self):
        pass


session = FakeSession()


result = eli_scraper.find_eli(
    "Regulation",
    2013,
    575,
    proxies={},
    max_recursion=3,
    recursion_depth=0,
    reference_date="2026-08-14",
    session=session,
)


print()
print("=" * 120)
print("RESULTAT")
print("=" * 120)

print(
    "Retour find_eli :",
    result,
)

print(
    "Nombre total d'appels :",
    len(session.calls),
)


print()
print("=" * 120)
print("APPELS")
print("=" * 120)

for index, url in enumerate(
    session.calls,
    start=1,
):
    print(
        index,
        url,
    )


dated_calls = [
    url
    for url in session.calls
    if url in DATED_URLS
]

undated_calls = [
    url
    for url in session.calls
    if url in UNDATED_URLS
]


print()
print("=" * 120)
print("ANALYSE")
print("=" * 120)

print(
    "Nombre URLs datées essayées :",
    len(dated_calls),
)

print(
    "Nombre URLs non datées essayées :",
    len(undated_calls),
)

print(
    "Fallback non daté atteint :",
    len(undated_calls) > 0,
)

print(
    "Une URL non datée était disponible :",
    True,
)


print()
print("=" * 120)
print("ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)

print(
    "Les 3 variantes datées sont essayées :",
    len(dated_calls) == 3,
)

print(
    "Fallback ELI non daté absent :",
    len(undated_calls) == 0,
)

print(
    "find_eli retourne None malgré fallback disponible :",
    (
        result is None
        and len(undated_calls) == 0
    ),
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)