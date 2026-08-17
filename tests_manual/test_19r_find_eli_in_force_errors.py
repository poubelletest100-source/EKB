from pathlib import Path
import sys

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19r — ERREURS is_in_force_eli DANS find_eli")
print("=" * 120)


R1 = "https://example.test/resource/R1"
R2 = "https://example.test/resource/R2"

SEARCH_URL = (
    "https://eur-lex.europa.eu/eli/"
    "reg/2013/575/2026-08-14"
)


# =============================================================================
# PAGE ELI AVEC DEUX LegalResource
# =============================================================================

HTML = f"""
<html>
  <head>
    <meta typeof="eli:LegalResource" about="{R1}" />
    <meta typeof="eli:LegalResource" about="{R2}" />
  </head>
</html>
"""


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
                f"HTTP {self.status_code} synthetic"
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

        self.calls.append(str(url))

        if str(url) == SEARCH_URL:
            return FakeResponse(
                text=HTML,
                status_code=200,
            )

        raise AssertionError(
            f"URL inattendue : {url}"
        )

    def close(self):
        pass


old_in_force = eli_scraper.is_in_force_eli


def execute_case(
    name,
    behaviors,
):

    print()
    print("=" * 120)
    print(name)
    print("=" * 120)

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

        behavior = behaviors[
            eli_url
        ]

        if isinstance(
            behavior,
            Exception,
        ):
            raise behavior

        return behavior


    eli_scraper.is_in_force_eli = (
        fake_in_force
    )

    session = FakeSession()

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
        "Appels statut :",
        status_calls,
    )


    return {
        "result": result,
        "error": error,
        "status_calls": status_calls,
    }


try:

    # =========================================================================
    # A — DERNIERE RESOURCE LEVE HTTPError,
    # PREMIERE SERAIT TRUE
    # =========================================================================

    a = execute_case(
        "A — R2 ERROR, R1 TRUE",
        {
            R1: True,
            R2: requests.HTTPError(
                "HTTP 500 R2 synthetic"
            ),
        },
    )


    # =========================================================================
    # B — DERNIERE RESOURCE LEVE RequestException,
    # PREMIERE SERAIT FALSE
    # =========================================================================

    b = execute_case(
        "B — R2 ERROR, R1 FALSE",
        {
            R1: False,
            R2: requests.ConnectionError(
                "Connection error R2 synthetic"
            ),
        },
    )


    # =========================================================================
    # C — R2 FALSE, PUIS R1 LEVE UNE ERREUR
    # =========================================================================

    c = execute_case(
        "C — R2 FALSE, R1 ERROR",
        {
            R1: requests.Timeout(
                "Timeout R1 synthetic"
            ),
            R2: False,
        },
    )


    # =========================================================================
    # D — LES DEUX LEVENT
    # =========================================================================

    d = execute_case(
        "D — R2 ERROR, R1 ERROR",
        {
            R1: requests.Timeout(
                "Timeout R1 synthetic"
            ),
            R2: requests.ConnectionError(
                "Connection error R2 synthetic"
            ),
        },
    )


    print()
    print("=" * 120)
    print("ASSERTIONS DIAGNOSTIQUES")
    print("=" * 120)


    print(
        "Erreur R2 empêche test R1 dans scénario A :",
        (
            a["error"] is not None
            and
            a["status_calls"] == [R2]
        ),
    )


    print(
        "Erreur RequestException remonte depuis find_eli :",
        isinstance(
            b["error"],
            requests.RequestException,
        ),
    )


    print(
        "Après R2=False, erreur R1 remonte :",
        (
            isinstance(
                c["error"],
                requests.RequestException,
            )
            and
            c["status_calls"] == [R2, R1]
        ),
    )


    print(
        "Toutes erreurs -> find_eli lève :",
        isinstance(
            d["error"],
            requests.RequestException,
        ),
    )


    print(
        "Fallback resources[-1] atteint malgré erreur :",
        any(
            case["result"] == R2
            and
            case["error"] is None
            for case in [a, b, c, d]
        ),
    )


finally:

    eli_scraper.is_in_force_eli = (
        old_in_force
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)