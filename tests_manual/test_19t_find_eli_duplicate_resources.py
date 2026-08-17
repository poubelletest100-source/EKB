from pathlib import Path
import sys

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19t — EFFET DES DOUBLONS LegalResource DANS find_eli")
print("=" * 120)


SEARCH_URL = (
    "https://eur-lex.europa.eu/eli/"
    "reg/2013/575/2026-08-14"
)

R1 = "https://example.test/resource/R1"
R2 = "https://example.test/resource/R2"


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

    def __init__(self, html):
        self.html = html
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
                text=self.html,
                status_code=200,
            )

        raise AssertionError(
            f"URL inattendue : {url}"
        )

    def close(self):
        pass


def make_html(resources):

    metas = "\n".join(
        f'<meta typeof="eli:LegalResource" about="{r}" />'
        for r in resources
    )

    return f"""
    <html>
      <head>
        {metas}
      </head>
    </html>
    """


old_in_force = eli_scraper.is_in_force_eli


def execute_case(
    name,
    resources,
    behavior_sequence,
):

    print()
    print("=" * 120)
    print(name)
    print("=" * 120)

    status_calls = []
    counters = {}

    def fake_in_force(
        eli_url,
        proxies=None,
        timeout=None,
        session=None,
    ):

        status_calls.append(eli_url)

        index = counters.get(
            eli_url,
            0,
        )

        counters[eli_url] = (
            index + 1
        )

        values = behavior_sequence[
            eli_url
        ]

        if index >= len(values):
            value = values[-1]
        else:
            value = values[index]

        if isinstance(
            value,
            Exception,
        ):
            raise value

        return value


    eli_scraper.is_in_force_eli = (
        fake_in_force
    )

    session = FakeSession(
        make_html(resources)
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
        "Resources HTML :",
        resources,
    )

    print(
        "Appels statut :",
        status_calls,
    )

    print(
        "Compteurs par URI :",
        counters,
    )

    print(
        "Retour find_eli :",
        result,
    )

    return {
        "result": result,
        "status_calls": status_calls,
        "counters": counters,
    }


try:

    # =========================================================================
    # A — DOUBLON R1 EN DERNIERE POSITION
    # Tous les statuts False.
    # =========================================================================

    a = execute_case(
        "A — [R1, R2, R1], TOUS FALSE",
        [R1, R2, R1],
        {
            R1: [False, False],
            R2: [False],
        },
    )


    # =========================================================================
    # B — MEMES URIs MAIS SANS DOUBLON FINAL
    # =========================================================================

    b = execute_case(
        "B — [R1, R2], TOUS FALSE",
        [R1, R2],
        {
            R1: [False],
            R2: [False],
        },
    )


    # =========================================================================
    # C — MEME URI R1 RETOURNE FALSE PUIS TRUE
    #
    # Le doublon permet-il une seconde évaluation différente ?
    # =========================================================================

    c = execute_case(
        "C — [R1, R2, R1], R1 FALSE PUIS TRUE",
        [R1, R2, R1],
        {
            R1: [False, True],
            R2: [False],
        },
    )


    # =========================================================================
    # D — PREMIERE OCCURRENCE R1 ERROR, SECONDE TRUE
    # =========================================================================

    d = execute_case(
        "D — [R1, R2, R1], R1 ERROR PUIS TRUE",
        [R1, R2, R1],
        {
            R1: [
                requests.ConnectionError(
                    "R1 synthetic error"
                ),
                True,
            ],
            R2: [False],
        },
    )


    print()
    print("=" * 120)
    print("ASSERTIONS DIAGNOSTIQUES")
    print("=" * 120)


    print(
        "Doublon final change le fallback :",
        (
            a["result"] == R1
            and
            b["result"] == R2
        ),
    )


    print(
        "Même URI peut être contrôlée plusieurs fois :",
        a["counters"].get(R1, 0) == 2,
    )


    print(
        "Doublon permet résultat différent au second contrôle :",
        (
            c["counters"].get(R1, 0) == 2
            and
            c["result"] == R1
        ),
    )


    print(
        "Erreur première occurrence puis succès seconde possible :",
        (
            d["counters"].get(R1, 0) == 2
            and
            d["result"] == R1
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