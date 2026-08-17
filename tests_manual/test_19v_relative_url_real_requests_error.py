from pathlib import Path
import sys

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19v — URI RELATIVE + VRAI is_in_force_eli + ERREUR REQUESTS")
print("=" * 120)


SEARCH_URL = (
    "https://eur-lex.europa.eu/eli/"
    "reg/2013/575/2026-08-14"
)

REL1 = "/eli/reg/2013/575"
REL2 = "eli/reg/2013/575"


HTML = f"""
<html>
<head>
<meta typeof="eli:LegalResource" about="{REL1}" />
<meta typeof="eli:LegalResource" about="{REL2}" />
</head>
</html>
"""


# =============================================================================
# FAKE RESPONSE UNIQUEMENT POUR LA PAGE DE RESOLUTION ELI
# =============================================================================

class FakeResponse:

    def __init__(
        self,
        *,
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


# =============================================================================
# SESSION HYBRIDE
#
# - SEARCH_URL : réponse locale synthétique
# - autres URLs : vraie requests.Session.get()
#
# Pour une URI relative, Requests doit échouer localement lors de
# la préparation de l'URL, sans accès réseau utile.
# =============================================================================

class HybridSession:

    def __init__(self):

        self.calls = []
        self.real = requests.Session()

    def get(
        self,
        url,
        *args,
        **kwargs,
    ):

        url_str = str(url)

        self.calls.append(
            url_str
        )

        if url_str == SEARCH_URL:

            return FakeResponse(
                text=HTML,
                status_code=200,
            )

        return self.real.get(
            url,
            *args,
            **kwargs,
        )

    def close(self):

        self.real.close()


# =============================================================================
# A — APPEL DIRECT DU VRAI is_in_force_eli
# =============================================================================

print()
print("=" * 120)
print("A — APPELS DIRECTS is_in_force_eli")
print("=" * 120)


direct_results = {}


for relative_url in [
    REL1,
    REL2,
]:

    session = HybridSession()

    result = None
    error = None

    try:

        result = eli_scraper.is_in_force_eli(
            relative_url,
            proxies={},
            session=session,
        )

    except Exception as exc:

        error = exc

    finally:

        session.close()


    direct_results[
        relative_url
    ] = {
        "result": result,
        "error": error,
    }


    print()
    print(
        "URI :",
        relative_url,
    )

    print(
        "Retour :",
        result,
    )

    print(
        "Exception :",
        (
            repr(error)
            if error is not None
            else None
        ),
    )

    print(
        "Type exception :",
        (
            type(error).__name__
            if error is not None
            else None
        ),
    )

    print(
        "Est RequestException :",
        isinstance(
            error,
            requests.RequestException,
        ),
    )


# =============================================================================
# B — PASSAGE COMPLET PAR find_eli
# =============================================================================

print()
print("=" * 120)
print("B — find_eli AVEC DEUX LegalResource RELATIVES")
print("=" * 120)


session = HybridSession()

result = None
error = None


try:

    result = eli_scraper.find_eli(
        "Regulation",
        2013,
        575,
        proxies={},
        reference_date="2026-08-14",
        session=session,
    )

except Exception as exc:

    error = exc


print(
    "Retour find_eli :",
    result,
)

print(
    "Exception find_eli :",
    (
        repr(error)
        if error is not None
        else None
    ),
)

print(
    "Type exception :",
    (
        type(error).__name__
        if error is not None
        else None
    ),
)


print()
print("Appels session :")

for index, url in enumerate(
    session.calls,
    start=1,
):

    print(
        index,
        url,
    )


session.close()


# =============================================================================
# ASSERTIONS
# =============================================================================

print()
print("=" * 120)
print("ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)


print(
    "REL1 lève une RequestException réelle :",
    isinstance(
        direct_results[
            REL1
        ][
            "error"
        ],
        requests.RequestException,
    ),
)


print(
    "REL2 lève une RequestException réelle :",
    isinstance(
        direct_results[
            REL2
        ][
            "error"
        ],
        requests.RequestException,
    ),
)


print(
    "find_eli absorbe les erreurs relatives :",
    error is None,
)


print(
    "find_eli retourne quand même une URI relative :",
    result in {
        REL1,
        REL2,
    },
)


print(
    "Fallback exact = dernière occurrence HTML :",
    result == REL2,
)


print(
    "Succès apparent malgré aucun statut vérifiable :",
    (
        error is None
        and
        result == REL2
    ),
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)