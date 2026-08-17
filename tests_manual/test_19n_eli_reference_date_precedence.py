from pathlib import Path
import sys

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19n — PRIORITE ET EVALUATION DE reference_date")
print("=" * 120)


# =============================================================================
# FAKE HTTP
# =============================================================================

class FakeResponse:

    status_code = 404
    text = ""

    def raise_for_status(self):

        raise requests.HTTPError(
            "HTTP 404 synthetic"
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

        return FakeResponse()


    def close(self):
        pass


# =============================================================================
# SAUVEGARDES
# =============================================================================

old_reference_date = (
    config.REFERENCE_DATE
)

old_today = (
    eli_scraper._today
)


today_calls = []


def fake_today():

    today_calls.append(
        len(today_calls) + 1
    )

    # On fait volontairement changer la date
    # entre les appels pour détecter si _today()
    # est recalculé.
    if len(today_calls) == 1:

        return "2099-01-01"

    return "2099-01-02"


def execute_case(
    name,
    *,
    explicit_date,
    config_date,
):

    config.REFERENCE_DATE = (
        config_date
    )

    session = FakeSession()


    result = eli_scraper.find_eli(
        "Regulation",
        2013,
        575,
        proxies={},
        reference_date=explicit_date,
        session=session,
    )


    print()
    print("=" * 120)
    print(name)
    print("=" * 120)

    print(
        "Date explicite :",
        explicit_date,
    )

    print(
        "config.REFERENCE_DATE :",
        config_date,
    )

    print(
        "Retour :",
        result,
    )

    print(
        "Nombre appels HTTP :",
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


    return session.calls


try:

    eli_scraper._today = (
        fake_today
    )


    # =========================================================================
    # A — DATE EXPLICITE DOIT GAGNER
    # =========================================================================

    calls_a = execute_case(
        "A — DATE EXPLICITE + CONFIG",
        explicit_date="2030-03-03",
        config_date="2040-04-04",
    )


    # =========================================================================
    # B — CONFIG DOIT GAGNER SUR _today
    # =========================================================================

    calls_b = execute_case(
        "B — None + CONFIG",
        explicit_date=None,
        config_date="2040-04-04",
    )


    # =========================================================================
    # C — None + CONFIG None → _today()
    # =========================================================================

    calls_c = execute_case(
        "C — None + CONFIG None — PREMIER APPEL TODAY",
        explicit_date=None,
        config_date=None,
    )


    # =========================================================================
    # D — NOUVEL APPEL → _today() EST-IL RECALCULE ?
    # =========================================================================

    calls_d = execute_case(
        "D — None + CONFIG None — SECOND APPEL TODAY",
        explicit_date=None,
        config_date=None,
    )


    # =========================================================================
    # ANALYSE
    # =========================================================================

    print()
    print("=" * 120)
    print("ANALYSE")
    print("=" * 120)


    print(
        "Nombre appels à _today() :",
        len(today_calls),
    )


    print(
        "Date explicite utilisée :",
        all(
            "/2030-03-03"
            in url
            for url in calls_a
        ),
    )


    print(
        "Config utilisée quand explicite=None :",
        all(
            "/2040-04-04"
            in url
            for url in calls_b
        ),
    )


    print(
        "_today premier appel utilisé :",
        all(
            "/2099-01-01"
            in url
            for url in calls_c
        ),
    )


    print(
        "_today second appel recalculé :",
        all(
            "/2099-01-02"
            in url
            for url in calls_d
        ),
    )


    # =========================================================================
    # ASSERTIONS DIAGNOSTIQUES
    # =========================================================================

    print()
    print("=" * 120)
    print("ASSERTIONS DIAGNOSTIQUES")
    print("=" * 120)


    print(
        "Priorité explicit > config :",
        all(
            "/2030-03-03"
            in url
            for url in calls_a
        ),
    )


    print(
        "Priorité config > today :",
        all(
            "/2040-04-04"
            in url
            for url in calls_b
        ),
    )


    print(
        "None + config None appelle _today :",
        len(today_calls) >= 1,
    )


    print(
        "_today est évalué par appel find_eli :",
        (
            len(today_calls) == 2
            and
            all(
                "/2099-01-01"
                in url
                for url in calls_c
            )
            and
            all(
                "/2099-01-02"
                in url
                for url in calls_d
            )
        ),
    )


finally:

    config.REFERENCE_DATE = (
        old_reference_date
    )

    eli_scraper._today = (
        old_today
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)