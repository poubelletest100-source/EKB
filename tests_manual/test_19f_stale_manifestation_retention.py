from pathlib import Path
import sys
import tempfile

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19f — CONSERVATION D'UNE ANCIENNE MANIFESTATION APRES ECHEC COURANT")
print("=" * 120)


ELI_URL = "https://example.test/eli/reg/2013/575"
NEW_XML_URL = "https://example.test/new/formex.zip"

NOTICE_MARKER = "/legal-content/EN/TXT/XML/"


class FakeResponse:

    def __init__(
        self,
        *,
        text="",
        content=b"",
        status_code=200,
        fail=False,
    ):
        self.text = text
        self.content = content
        self.status_code = status_code
        self.fail = fail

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
            </html>
            """

            return FakeResponse(
                text=html,
                content=html.encode("utf-8"),
            )

        # ---------------------------------------------------------------------
        # NOTICE
        # ---------------------------------------------------------------------

        if NOTICE_MARKER in url:

            xml = f"""
            <NOTICE>
              <MANIFESTATION MANIFESTATION-TYPE="fmx4">
                <MANIFESTATION_HAS_ITEM>
                  <SAMEAS>
                    <VALUE>{NEW_XML_URL}</VALUE>
                  </SAMEAS>
                </MANIFESTATION_HAS_ITEM>
              </MANIFESTATION>
            </NOTICE>
            """

            return FakeResponse(
                text=xml,
                content=xml.encode("utf-8"),
            )

        # ---------------------------------------------------------------------
        # NOUVELLE MANIFESTATION :
        # échec total du run courant
        # ---------------------------------------------------------------------

        if url == NEW_XML_URL:

            return FakeResponse(
                status_code=500,
                fail=True,
            )

        raise AssertionError(
            f"URL inattendue : {url}"
        )

    def close(self):
        pass


with tempfile.TemporaryDirectory() as tmp:

    output_path = Path(tmp)

    doc_path = (
        output_path
        / "32013R0575"
    )

    xml_dir = (
        doc_path
        / "xml"
    )

    xml_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    # =========================================================================
    # ANCIEN ARTEFACT
    # =========================================================================

    old_xml = (
        xml_dir
        / "OLD_STALE_FORMEX.xml"
    )

    old_xml.write_text(
        """
        <OLD_STALE_FORMEX>
            OLD_STALE_XML_CONTENT
        </OLD_STALE_FORMEX>
        """,
        encoding="utf-8",
    )


    print()
    print("=" * 120)
    print("AVANT LE RUN")
    print("=" * 120)

    print(
        "Ancien XML existe :",
        old_xml.is_file(),
    )

    print(
        "Ancien XML contient signature stale :",
        "OLD_STALE_XML_CONTENT"
        in old_xml.read_text(
            encoding="utf-8"
        ),
    )


    # =========================================================================
    # VRAI scrape_eli_content
    # =========================================================================

    session = FakeSession()


    result = (
        eli_scraper.scrape_eli_content(
            ELI_URL,
            proxies={},
            output_path=output_path,
            extract_zips=True,
            session=session,
        )
    )


    print()
    print("=" * 120)
    print("APRES scrape_eli_content")
    print("=" * 120)

    print(
        "Retour :",
        result,
    )

    print(
        "Ancien XML existe encore :",
        old_xml.is_file(),
    )

    stale_content_preserved = (
        old_xml.is_file()
        and
        "OLD_STALE_XML_CONTENT"
        in old_xml.read_text(
            encoding="utf-8"
        )
    )

    print(
        "Contenu stale conservé :",
        stale_content_preserved,
    )

    eli_marker = (
        doc_path
        / "eli_url.txt"
    )

    print(
        "eli_url.txt existe :",
        eli_marker.is_file(),
    )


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


    # =========================================================================
    # scrape_from_tuple REEL
    # =========================================================================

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


        tuple_result = (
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


    print()
    print("=" * 120)
    print("APRES scrape_from_tuple")
    print("=" * 120)

    print(
        "Retour scrape_from_tuple :",
        tuple_result,
    )

    print(
        "Ancien XML toujours présent :",
        old_xml.is_file(),
    )


    print()
    print("=" * 120)
    print("ASSERTIONS DIAGNOSTIQUES")
    print("=" * 120)

    print(
        "Téléchargement courant XML échoue :",
        NEW_XML_URL
        in session.calls,
    )

    print(
        "Ancien XML survit à l'échec courant :",
        stale_content_preserved,
    )

    print(
        "scrape_eli_content retourne néanmoins un chemin :",
        result is not None,
    )

    print(
        "scrape_from_tuple retourne néanmoins True :",
        tuple_result is True,
    )

    print(
        "True + ancienne manifestation toujours présente :",
        (
            tuple_result is True
            and old_xml.is_file()
        ),
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)