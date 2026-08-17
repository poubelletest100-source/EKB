from pathlib import Path
import sys

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19p — SELECTION DES LegalResource ET STATUT IN_FORCE")
print("=" * 120)


SEARCH_URL = (
    "https://eur-lex.europa.eu/eli/"
    "reg/2013/575/2026-08-14"
)

R1 = "https://example.test/resource/OLD"
R2 = "https://example.test/resource/NEW"


# =============================================================================
# FAKE HTTP POUR LA PAGE DE RESOLUTION
# =============================================================================

class FakeResponse:

    def __init__(
        self,
        *,
        text="",
        status_code=200,
    ):
        self.text = text
        self.status_code = status_code

    def raise_for_status(self):

        if self.status_code >= 400:
            raise requests.HTTPError(
                f"HTTP {self.status_code}"
            )


class FakeSession:

    def __init__(
        self,
        html,
    ):
        self.html = html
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
                text=self.html,
                status_code=200,
            )

        raise AssertionError(
            f"URL HTTP inattendue : {url}"
        )

    def close(self):
        pass


# =============================================================================
# HTML HELPERS
# =============================================================================

def html_resources(
    *resources,
):

    metas = "\n".join(
        f'<meta typeof="eli:LegalResource" about="{url}" />'
        for url in resources
    )

    return f"""
    <html>
      <head>
        {metas}
      </head>
      <body></body>
    </html>
    """


# =============================================================================
# SAUVEGARDE
# =============================================================================

old_in_force = (
    eli_scraper.is_in_force_eli
)


# =============================================================================
# EXECUTION D'UN SCENARIO
# =============================================================================

def execute_case(
    name,
    resources,
    statuses,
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

        return statuses[
            eli_url
        ]

    eli_scraper.is_in_force_eli = (
        fake_in_force
    )

    session = FakeSession(
        html_resources(
            *resources
        )
    )

    result = eli_scraper.find_eli(
        "Regulation",
        2013,
        575,
        proxies={},
        reference_date="2026-08-14",
        session=session,
    )

    print(
        "Resources :",
        resources,
    )

    print(
        "Statuses simulés :",
        statuses,
    )

    print(
        "Retour find_eli :",
        result,
    )

    print(
        "Appels is_in_force_eli :",
        status_calls,
    )

    return {
        "result": result,
        "status_calls": status_calls,
        "http_calls": session.calls,
    }


try:

    # =========================================================================
    # A — UNE SEULE RESOURCE, EXPLICITEMENT NOT IN FORCE
    #
    # Si le statut n'est jamais consulté, cela confirme le bypass.
    # =========================================================================

    a = execute_case(
        "A — RESOURCE UNIQUE, STATUT FALSE",
        [R1],
        {
            R1: False,
        },
    )


    # =========================================================================
    # B — DEUX RESOURCES, LA DERNIERE EST IN FORCE
    # =========================================================================

    b = execute_case(
        "B — DEUX RESOURCES, DERNIERE TRUE",
        [R1, R2],
        {
            R1: False,
            R2: True,
        },
    )


    # =========================================================================
    # C — DEUX RESOURCES, DERNIERE FALSE, PREMIERE TRUE
    #
    # L'ordre reversed doit tester R2 puis R1.
    # =========================================================================

    c = execute_case(
        "C — DEUX RESOURCES, PREMIERE TRUE",
        [R1, R2],
        {
            R1: True,
            R2: False,
        },
    )


    # =========================================================================
    # D — TOUTES LES RESOURCES NOT IN FORCE
    #
    # Le code semble retourner resources[-1] malgré tout.
    # =========================================================================

    d = execute_case(
        "D — TOUTES LES RESOURCES FALSE",
        [R1, R2],
        {
            R1: False,
            R2: False,
        },
    )


    # =========================================================================
    # ANALYSE
    # =========================================================================

    print()
    print("=" * 120)
    print("ASSERTIONS DIAGNOSTIQUES")
    print("=" * 120)


    print(
        "Resource unique retournée sans contrôle statut :",
        (
            a["result"] == R1
            and
            a["status_calls"] == []
        ),
    )


    print(
        "Avec plusieurs resources, ordre inverse utilisé :",
        (
            c["status_calls"]
            == [R2, R1]
        ),
    )


    print(
        "Dernière resource TRUE sélectionnée :",
        b["result"] == R2,
    )


    print(
        "Première resource TRUE sélectionnée après rejet dernière :",
        c["result"] == R1,
    )


    print(
        "Toutes FALSE mais une resource est quand même retournée :",
        (
            d["result"] == R2
            and
            d["status_calls"]
            == [R2, R1]
        ),
    )


    print(
        "Fallback toutes FALSE = dernière resource :",
        d["result"] == R2,
    )


finally:

    eli_scraper.is_in_force_eli = (
        old_in_force
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)