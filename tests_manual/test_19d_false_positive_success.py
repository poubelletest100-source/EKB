from pathlib import Path
import sys
import tempfile

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19d — SUCCES ELI AVEC ZERO MANIFESTATION")
print("=" * 120)


ELI_URL = "https://example.test/eli/reg/2013/575"
NOTICE_URL_MARKER = "/legal-content/EN/TXT/XML/"

FMX_URL = "https://example.test/content/formex.zip"
PDF_URL = "https://example.test/content/document.pdf"
HTML_URL = "https://example.test/content/document.xhtml"


# =============================================================================
# REPONSES SYNTHETIQUES
# =============================================================================

class FakeResponse:

    def __init__(
        self,
        *,
        text="",
        content=b"",
        status_code=200,
        fail=False,
        headers=None,
    ):
        self.text = text
        self.content = content
        self.status_code = status_code
        self.fail = fail
        self.headers = headers or {}


    def raise_for_status(self):

        if self.fail or self.status_code >= 400:

            raise requests.HTTPError(
                f"HTTP {self.status_code} synthetic failure"
            )


    def iter_content(
        self,
        chunk_size=65536,
    ):

        if self.content:
            yield self.content


# =============================================================================
# SESSION SYNTHETIQUE
# =============================================================================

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

        self.calls.append(
            url
        )


        # ---------------------------------------------------------------------
        # PAGE ELI
        # ---------------------------------------------------------------------

        if url == ELI_URL:

            html = """
            <html>
              <head>
                <meta
                  property="eli:id_local"
                  content="32013R0575"
                />
              </head>
              <body>
                Synthetic ELI page
              </body>
            </html>
            """

            return FakeResponse(
                text=html,
                content=html.encode("utf-8"),
                status_code=200,
            )


        # ---------------------------------------------------------------------
        # NOTICE XML EUR-LEX
        #
        # Trois manifestations sont annoncées.
        # ---------------------------------------------------------------------

        if NOTICE_URL_MARKER in url:

            xml = f"""
            <NOTICE>
              <MANIFESTATION MANIFESTATION-TYPE="fmx4">
                <MANIFESTATION_HAS_ITEM>
                  <SAMEAS>
                    <VALUE>{FMX_URL}</VALUE>
                  </SAMEAS>
                </MANIFESTATION_HAS_ITEM>
              </MANIFESTATION>

              <MANIFESTATION MANIFESTATION-TYPE="pdfa1a">
                <MANIFESTATION_HAS_ITEM>
                  <SAMEAS>
                    <VALUE>{PDF_URL}</VALUE>
                  </SAMEAS>
                </MANIFESTATION_HAS_ITEM>
              </MANIFESTATION>

              <MANIFESTATION MANIFESTATION-TYPE="xhtml">
                <MANIFESTATION_HAS_ITEM>
                  <SAMEAS>
                    <VALUE>{HTML_URL}</VALUE>
                  </SAMEAS>
                </MANIFESTATION_HAS_ITEM>
              </MANIFESTATION>
            </NOTICE>
            """

            return FakeResponse(
                text=xml,
                content=xml.encode("utf-8"),
                status_code=200,
            )


        # ---------------------------------------------------------------------
        # TOUS LES TELECHARGEMENTS DE MANIFESTATIONS ECHOUENT
        # ---------------------------------------------------------------------

        if url in {
            FMX_URL,
            PDF_URL,
            HTML_URL,
        }:

            return FakeResponse(
                status_code=500,
                fail=True,
            )


        raise AssertionError(
            f"URL inattendue : {url}"
        )


    def close(self):
        pass


# =============================================================================
# PARTIE A — scrape_eli_content REEL
# =============================================================================

print()
print("=" * 120)
print("PARTIE A — scrape_eli_content")
print("=" * 120)


with tempfile.TemporaryDirectory() as tmp:

    output_path = Path(tmp)

    session = FakeSession()


    result = eli_scraper.scrape_eli_content(
        ELI_URL,
        proxies={},
        output_path=output_path,
        extract_zips=True,
        session=session,
    )


    print(
        "Retour scrape_eli_content :",
        result,
    )


    doc_path = (
        Path(result)
        if result
        else None
    )


    print(
        "Doc path existe :",
        bool(
            doc_path
            and doc_path.is_dir()
        ),
    )


    # =========================================================================
    # INVENTAIRE
    # =========================================================================

    files = []

    if doc_path and doc_path.exists():

        files = sorted(
            p
            for p in doc_path.rglob("*")
            if p.is_file()
        )


    print()
    print("Fichiers présents :")

    for path in files:

        print(
            " -",
            path.relative_to(
                doc_path
            ),
        )


    useful_files = [
        path
        for path in files
        if path.name != "eli_url.txt"
    ]


    eli_marker = (
        doc_path
        / "eli_url.txt"
        if doc_path
        else None
    )


    print()
    print(
        "eli_url.txt existe :",
        bool(
            eli_marker
            and eli_marker.is_file()
        ),
    )

    print(
        "Nombre de manifestations utiles :",
        len(
            useful_files
        ),
    )


    # =========================================================================
    # PARTIE B — scrape_from_tuple REEL
    #
    # On remplace uniquement :
    # - build_session pour utiliser notre FakeSession ;
    # - find_eli pour éviter toute résolution réseau.
    #
    # scrape_from_tuple et scrape_eli_content restent réels.
    # =========================================================================

    print()
    print("=" * 120)
    print("PARTIE B — scrape_from_tuple")
    print("=" * 120)


    old_build_session = (
        eli_scraper.build_session
    )

    old_find_eli = (
        eli_scraper.find_eli
    )


    tuple_session = FakeSession()


    def fake_build_session(
        proxies=None,
    ):

        return tuple_session


    def fake_find_eli(
        doc_type,
        year,
        number,
        proxies=None,
        max_recursion=None,
        recursion_depth=0,
        timeout=None,
        core_url=None,
        reference_date=None,
        session=None,
    ):

        return ELI_URL


    try:

        eli_scraper.build_session = (
            fake_build_session
        )

        eli_scraper.find_eli = (
            fake_find_eli
        )


        result_tuple = (
            eli_scraper.scrape_from_tuple(
                (
                    "Regulation",
                    2013,
                    575,
                ),
                proxies={},
                output_path=output_path,
            )
        )


    finally:

        eli_scraper.build_session = (
            old_build_session
        )

        eli_scraper.find_eli = (
            old_find_eli
        )


    print(
        "Retour scrape_from_tuple :",
        result_tuple,
    )


    # =========================================================================
    # ETAT FINAL
    # =========================================================================

    final_doc_path = (
        output_path
        / "32013R0575"
    )


    final_files = (
        sorted(
            p
            for p
            in final_doc_path.rglob("*")
            if p.is_file()
        )
        if final_doc_path.exists()
        else []
    )


    final_useful = [
        path
        for path
        in final_files
        if path.name != "eli_url.txt"
    ]


    print()
    print("=" * 120)
    print("ETAT FINAL")
    print("=" * 120)


    print(
        "Dossier CELEX existe :",
        final_doc_path.is_dir(),
    )

    print(
        "eli_url.txt existe :",
        (
            final_doc_path
            / "eli_url.txt"
        ).is_file(),
    )

    print(
        "Manifestations utiles présentes :",
        len(
            final_useful
        ),
    )


    print()
    print("Appels HTTP synthétiques :")

    for url in tuple_session.calls:

        print(
            " -",
            url,
        )


    # =========================================================================
    # ASSERTIONS
    # =========================================================================

    print()
    print("=" * 120)
    print("ASSERTIONS DIAGNOSTIQUES")
    print("=" * 120)


    print(
        "scrape_eli_content retourne un chemin :",
        result is not None,
    )


    print(
        "0 manifestation utile après scrape_eli_content :",
        len(
            useful_files
        )
        == 0,
    )


    print(
        "eli_url.txt seul suffit au dossier :",
        bool(
            eli_marker
            and eli_marker.is_file()
        ),
    )


    print(
        "scrape_from_tuple retourne True :",
        result_tuple is True,
    )


    print(
        "scrape_from_tuple=True avec 0 manifestation utile :",
        (
            result_tuple is True
            and len(
                final_useful
            )
            == 0
        ),
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)