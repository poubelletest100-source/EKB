from pathlib import Path
import sys
import tempfile

import pandas as pd
import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19o — DATE DE REFERENCE PAR DOCUMENT DANS UN MEME STAGE2")
print("=" * 120)


# =============================================================================
# FAKE HTTP
# =============================================================================

class FakeResponse:

    def __init__(
        self,
        status_code=404,
    ):
        self.status_code = status_code
        self.text = ""
        self.content = b""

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

        self.calls.append(
            str(url)
        )

        return FakeResponse(
            404
        )

    def close(self):
        pass


# =============================================================================
# PARALLEL SYNCHRONE
#
# On garde les vraies fonctions Stage2,
# mais on exécute les jobs séquentiellement afin de contrôler précisément
# l'ordre des appels à _today().
# =============================================================================

def fake_delayed(func):

    def wrapper(
        *args,
        **kwargs,
    ):
        return (
            func,
            args,
            kwargs,
        )

    return wrapper


class FakeParallel:

    def __init__(
        self,
        *args,
        **kwargs,
    ):
        pass

    def __call__(
        self,
        tasks,
    ):

        results = []

        for func, args, kwargs in tasks:

            results.append(
                func(
                    *args,
                    **kwargs,
                )
            )

        return results


# =============================================================================
# DEUX DOCUMENTS DU MEME Stage2
# =============================================================================

df = pd.DataFrame(
    [
        {
            "CELEX": "32013R0575",
            "Type": "Regulation",
            "Year": 2013,
            "Number": 575,
        },
        {
            "CELEX": "32013L0036",
            "Type": "Directive",
            "Year": 2013,
            "Number": 36,
        },
    ]
)


# =============================================================================
# SAUVEGARDES RUNTIME
# =============================================================================

old_data_path = (
    config.DATA_PATH
)

old_reference_date = (
    config.REFERENCE_DATE
)

old_today = (
    eli_scraper._today
)

old_build_session = (
    eli_scraper.build_session
)

old_parallel = (
    eli_scraper.Parallel
)

old_delayed = (
    eli_scraper.delayed
)


# =============================================================================
# FAKE TODAY
#
# On simule un run traversant minuit :
#
# document 1 -> 2099-12-31
# document 2 -> 2100-01-01
# =============================================================================

today_values = [
    "2099-12-31",
    "2100-01-01",
]

today_calls = []


def fake_today():

    index = len(
        today_calls
    )

    today_calls.append(
        index
    )

    if index < len(
        today_values
    ):
        return today_values[
            index
        ]

    return today_values[
        -1
    ]


# =============================================================================
# UNE SESSION PAR DOCUMENT
# =============================================================================

sessions = []


def fake_build_session(
    proxies=None,
):

    session = FakeSession()

    sessions.append(
        session
    )

    return session


# =============================================================================
# EXECUTION
# =============================================================================

try:

    with tempfile.TemporaryDirectory() as tmp:

        root = Path(tmp)

        # ---------------------------------------------------------------------
        # IMPORTANT :
        #
        # run() n'accepte pas output_path.
        # On adapte donc uniquement la CONFIG DU TEST,
        # conformément à la vraie signature runtime.
        # ---------------------------------------------------------------------

        config.DATA_PATH = (
            root
            / "data"
        )

        config.REFERENCE_DATE = None


        eli_scraper._today = (
            fake_today
        )

        eli_scraper.build_session = (
            fake_build_session
        )

        eli_scraper.Parallel = (
            FakeParallel
        )

        eli_scraper.delayed = (
            fake_delayed
        )


        print()
        print("=" * 120)
        print("CONFIGURATION TEST")
        print("=" * 120)

        print(
            "DATA_PATH :",
            config.DATA_PATH,
        )

        print(
            "REFERENCE_DATE :",
            config.REFERENCE_DATE,
        )


        # =====================================================================
        # VRAI eli_scraper.run()
        # =====================================================================

        print()
        print("=" * 120)
        print("EXECUTION STAGE2")
        print("=" * 120)


        result = (
            eli_scraper.run(
                df,
                proxies={},
                limit=None,
            )
        )


        # =====================================================================
        # RESULTAT
        # =====================================================================

        print()
        print("=" * 120)
        print("RESULTAT")
        print("=" * 120)

        print(
            "Retour Stage2 :",
            result,
        )

        print(
            "Nombre appels _today :",
            len(
                today_calls
            ),
        )

        print(
            "Valeurs simulées attendues :",
            today_values,
        )


        # =====================================================================
        # COLLECTE DES URLS
        # =====================================================================

        all_calls = []

        for session in sessions:

            all_calls.extend(
                session.calls
            )


        print()
        print("=" * 120)
        print("URLS APPELEES")
        print("=" * 120)


        for index, url in enumerate(
            all_calls,
            start=1,
        ):

            print(
                index,
                url,
            )


        # =====================================================================
        # URLS PAR DOCUMENT
        # =====================================================================

        regulation_calls = [
            url
            for url in all_calls
            if "/2013/575/"
            in url
        ]


        directive_calls = [
            url
            for url in all_calls
            if "/2013/36/"
            in url
        ]


        calls_day1 = [
            url
            for url in all_calls
            if "/2099-12-31"
            in url
        ]


        calls_day2 = [
            url
            for url in all_calls
            if "/2100-01-01"
            in url
        ]


        # =====================================================================
        # ANALYSE
        # =====================================================================

        print()
        print("=" * 120)
        print("ANALYSE")
        print("=" * 120)


        print(
            "Appels Regulation 2013/575 :",
            len(
                regulation_calls
            ),
        )

        print(
            "Appels Directive 2013/36 :",
            len(
                directive_calls
            ),
        )

        print(
            "Appels utilisant 2099-12-31 :",
            len(
                calls_day1
            ),
        )

        print(
            "Appels utilisant 2100-01-01 :",
            len(
                calls_day2
            ),
        )


        regulation_day1 = (
            len(
                regulation_calls
            )
            > 0
            and
            all(
                "/2099-12-31"
                in url
                for url in regulation_calls
            )
        )


        directive_day2 = (
            len(
                directive_calls
            )
            > 0
            and
            all(
                "/2100-01-01"
                in url
                for url in directive_calls
            )
        )


        multiple_dates = (
            len(
                calls_day1
            )
            > 0
            and
            len(
                calls_day2
            )
            > 0
        )


        print(
            "Premier document utilise première date :",
            regulation_day1,
        )

        print(
            "Deuxième document utilise seconde date :",
            directive_day2,
        )

        print(
            "Deux dates différentes dans le même Stage2 :",
            multiple_dates,
        )


        # =====================================================================
        # ASSERTIONS DIAGNOSTIQUES
        # =====================================================================

        print()
        print("=" * 120)
        print("ASSERTIONS DIAGNOSTIQUES")
        print("=" * 120)


        print(
            "_today appelé exactement une fois par document :",
            len(
                today_calls
            )
            == 2,
        )


        print(
            "Premier document utilise première date :",
            regulation_day1,
        )


        print(
            "Deuxième document utilise seconde date :",
            directive_day2,
        )


        print(
            "Un même Stage2 peut utiliser plusieurs dates :",
            multiple_dates,
        )


        print(
            "Les deux documents ont été tentés :",
            (
                len(
                    regulation_calls
                )
                > 0
                and
                len(
                    directive_calls
                )
                > 0
            ),
        )


finally:

    # =========================================================================
    # RESTAURATION
    # =========================================================================

    config.DATA_PATH = (
        old_data_path
    )

    config.REFERENCE_DATE = (
        old_reference_date
    )

    eli_scraper._today = (
        old_today
    )

    eli_scraper.build_session = (
        old_build_session
    )

    eli_scraper.Parallel = (
        old_parallel
    )

    eli_scraper.delayed = (
        old_delayed
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)