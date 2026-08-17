from pathlib import Path
import inspect
import sys
import tempfile

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19w — URI RELATIVE RETOURNEE PAR find_eli DANS scrape_from_tuple")
print("=" * 120)


# =============================================================================
# INTROSPECTION
# =============================================================================

print()
print("=" * 120)
print("SIGNATURE scrape_from_tuple")
print("=" * 120)

signature = inspect.signature(
    eli_scraper.scrape_from_tuple
)

print(signature)


# =============================================================================
# CONSTANTES
# =============================================================================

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
# FAKE RESPONSE POUR LA PAGE DE RESOLUTION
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
# SEARCH_URL -> réponse synthétique
# URI relative -> vraie requests.Session.get()
#                 donc MissingSchema réel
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
# SAUVEGARDES
# =============================================================================

old_build_session = (
    eli_scraper.build_session
)

old_reference_date = (
    eli_scraper.config.REFERENCE_DATE
)


session = HybridSession()


def fake_build_session(
    proxies=None,
):

    return session


# =============================================================================
# EXECUTION
# =============================================================================

try:

    eli_scraper.build_session = (
        fake_build_session
    )

    # Date figée pour reproduire SEARCH_URL exactement.
    eli_scraper.config.REFERENCE_DATE = (
        "2026-08-14"
    )


    with tempfile.TemporaryDirectory() as tmp:

        output_path = Path(tmp)


        print()
        print("=" * 120)
        print("EXECUTION scrape_from_tuple")
        print("=" * 120)


        result = None
        error = None


        try:

            # -------------------------------------------------------------
            # Signature runtime attendue :
            # scrape_from_tuple(
            #     doc_type,
            #     year,
            #     number,
            #     proxies,
            #     output_path,
            #     extract_zips,
            # )
            #
            # Si le runtime affiche une signature différente en tête
            # du résultat, on adaptera uniquement le harnais.
            # -------------------------------------------------------------

            result = eli_scraper.scrape_from_tuple(
               (
		 "Regulation",
                2013,
                575,
		),
                proxies={},
                output_path=output_path,
                )

        except Exception as exc:

            error = exc


        print()
        print("=" * 120)
        print("RESULTAT")
        print("=" * 120)


        print(
            "Retour scrape_from_tuple :",
            result,
        )

        print(
            "Exception externe :",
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


        # =================================================================
        # APPELS
        # =================================================================

        print()
        print("=" * 120)
        print("APPELS SESSION")
        print("=" * 120)


        for index, url in enumerate(
            session.calls,
            start=1,
        ):

            print(
                index,
                url,
            )


        relative_calls = [
            url
            for url in session.calls
            if url in {
                REL1,
                REL2,
            }
        ]


        # =================================================================
        # ARTEFACTS
        # =================================================================

        print()
        print("=" * 120)
        print("ARTEFACTS")
        print("=" * 120)


        files = sorted(
            p
            for p in output_path.rglob("*")
            if p.is_file()
        )


        for path in files:

            print(
                path.relative_to(
                    output_path
                )
            )


        dirs = sorted(
            p
            for p in output_path.rglob("*")
            if p.is_dir()
        )


        print(
            "Nombre fichiers :",
            len(files),
        )

        print(
            "Nombre sous-dossiers :",
            len(dirs),
        )


        # =================================================================
        # ASSERTIONS
        # =================================================================

        print()
        print("=" * 120)
        print("ASSERTIONS DIAGNOSTIQUES")
        print("=" * 120)


        print(
            "find_eli a tenté les URI relatives :",
            len(relative_calls) >= 2,
        )


        print(
            "scrape_from_tuple ne lève pas vers l'appelant :",
            error is None,
        )


        print(
            "scrape_from_tuple retourne False :",
            result is False,
        )


        print(
            "Aucun fichier utile produit :",
            len(files) == 0,
        )


        print(
            "Faux succès find_eli devient échec document Stage2 :",
            (
                error is None
                and
                result is False
                and
                len(files) == 0
            ),
        )


finally:

    eli_scraper.build_session = (
        old_build_session
    )

    eli_scraper.config.REFERENCE_DATE = (
        old_reference_date
    )

    session.close()


print()
print("=" * 120)
print("FIN")
print("=" * 120)