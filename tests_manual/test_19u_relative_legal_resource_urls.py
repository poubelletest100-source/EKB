from pathlib import Path
import sys

import requests
from bs4 import BeautifulSoup


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19u — URIs RELATIVES DANS eli:LegalResource")
print("=" * 120)


ABS = "https://example.test/resource/ABS"
REL = "/eli/reg/2013/575"
REL_NO_SLASH = "eli/reg/2013/575"


# =============================================================================
# A — EXTRACTION PURE
# =============================================================================

html = f"""
<html>
<head>
<meta typeof="eli:LegalResource" about="{ABS}" />
<meta typeof="eli:LegalResource" about="{REL}" />
<meta typeof="eli:LegalResource" about="{REL_NO_SLASH}" />
</head>
</html>
"""

soup = BeautifulSoup(
    html,
    "lxml",
)

resources = eli_scraper._legal_resources(
    soup
)


print()
print("=" * 120)
print("EXTRACTION")
print("=" * 120)

print(
    "Resources :",
    resources,
)


# =============================================================================
# B — PASSAGE DANS find_eli
# =============================================================================

SEARCH_URL = (
    "https://eur-lex.europa.eu/eli/"
    "reg/2013/575/2026-08-14"
)


class FakeResponse:

    def __init__(
        self,
        text="",
        status_code=200,
    ):
        self.text = text
        self.content = text.encode("utf-8")
        self.status_code = status_code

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

        if str(url) == SEARCH_URL:
            return FakeResponse(
                text=html,
                status_code=200,
            )

        raise AssertionError(
            f"URL inattendue dans FakeSession : {url}"
        )

    def close(self):
        pass


old_in_force = eli_scraper.is_in_force_eli

status_calls = []


def fake_in_force(
    eli_url,
    proxies=None,
    timeout=None,
    session=None,
):

    status_calls.append(
        eli_url
    )

    return False


try:

    eli_scraper.is_in_force_eli = (
        fake_in_force
    )

    session = FakeSession()

    result = eli_scraper.find_eli(
        "Regulation",
        2013,
        575,
        proxies={},
        reference_date="2026-08-14",
        session=session,
    )


    print()
    print("=" * 120)
    print("find_eli")
    print("=" * 120)

    print(
        "Appels is_in_force_eli :",
        status_calls,
    )

    print(
        "Retour find_eli :",
        result,
    )


finally:

    eli_scraper.is_in_force_eli = (
        old_in_force
    )


# =============================================================================
# ASSERTIONS
# =============================================================================

print()
print("=" * 120)
print("ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)


print(
    "URI absolue conservée :",
    ABS in resources,
)


print(
    "URI relative /... conservée telle quelle :",
    REL in resources,
)


print(
    "URI relative sans slash conservée telle quelle :",
    REL_NO_SLASH in resources,
)


print(
    "Aucune normalisation URL visible :",
    resources == [
        ABS,
        REL,
        REL_NO_SLASH,
    ],
)


print(
    "find_eli passe URI relative à is_in_force_eli :",
    any(
        url == REL
        or url == REL_NO_SLASH
        for url in status_calls
    ),
)


print(
    "Fallback peut retourner URI relative :",
    result == REL_NO_SLASH,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)