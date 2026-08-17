from pathlib import Path
import sys
import tempfile

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19g — NOTICE XML SAUVEGARDEE COMME FALLBACK XML")
print("=" * 120)


ELI_URL = "https://example.test/eli/reg/2013/575"

NOTICE_URL = (
    f"{eli_scraper.config.EURLEX_BASE_URL}"
    f"/legal-content/EN/TXT/XML/"
    f"?uri=CELEX:32013R0575"
)


NOTICE_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<NOTICE>
    <EXPRESSION>
        <ID_CELEX>32013R0575</ID_CELEX>
    </EXPRESSION>
    <SYNTHETIC_NOTICE_MARKER>
        THIS_IS_A_NOTICE_NOT_FORMEX
    </SYNTHETIC_NOTICE_MARKER>
</NOTICE>
"""


ELI_HTML = """
<html>
  <head>
    <meta
      property="eli:id_local"
      content="32013R0575"
    />
  </head>
</html>
"""


# =============================================================================
# FAKE RESPONSE
# =============================================================================

class FakeResponse:

    def __init__(
        self,
        *,
        text="",
        content=b"",
        status_code=200,
    ):
        self.text = text
        self.content = content
        self.status_code = status_code


    def raise_for_status(self):

        if self.status_code >= 400:

            raise requests.HTTPError(
                f"HTTP {self.status_code}"
            )


    def iter_content(
        self,
        chunk_size=65536,
    ):

        if self.content:
            yield self.content


# =============================================================================
# FAKE SESSION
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


        if url == ELI_URL:

            return FakeResponse(
                text=ELI_HTML,
                content=ELI_HTML.encode("utf-8"),
            )


        if url == NOTICE_URL:

            return FakeResponse(
                text=NOTICE_XML.decode("utf-8"),
                content=NOTICE_XML,
            )


        # Fallback PDF / HTML :
        # on les fait échouer pour isoler le XML.
        if "/TXT/PDF/" in url:

            return FakeResponse(
                status_code=500,
            )


        if "/TXT/HTML/" in url:

            return FakeResponse(
                status_code=500,
            )


        raise AssertionError(
            f"URL inattendue : {url}"
        )


    def close(self):
        pass


# =============================================================================
# EXECUTION
# =============================================================================

with tempfile.TemporaryDirectory() as tmp:

    output_path = Path(tmp)

    session = FakeSession()


    print()
    print("=" * 120)
    print("URL NOTICE")
    print("=" * 120)

    print(
        NOTICE_URL
    )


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
    print("RESULTAT")
    print("=" * 120)

    print(
        "Retour scrape_eli_content :",
        result,
    )


    doc_path = (
        output_path
        / "32013R0575"
    )


    fallback_xml = (
        doc_path
        / "xml"
        / "32013R0575.xml"
    )


    print(
        "Fallback XML existe :",
        fallback_xml.is_file(),
    )


    if fallback_xml.is_file():

        content = (
            fallback_xml.read_bytes()
        )

    else:

        content = b""


    print(
        "Contient marqueur NOTICE :",
        b"THIS_IS_A_NOTICE_NOT_FORMEX"
        in content,
    )


    print(
        "Commence par XML :",
        content.lstrip().startswith(
            b"<?xml"
        ),
    )


    print()
    print("=" * 120)
    print("APPELS HTTP")
    print("=" * 120)


    for index, url in enumerate(
        session.calls,
        start=1,
    ):

        print(
            index,
            url,
        )


    notice_call_count = sum(
        1
        for url in session.calls
        if url == NOTICE_URL
    )


    print()
    print(
        "Nombre d'appels à la même URL XML :",
        notice_call_count,
    )


    # =========================================================================
    # INVENTAIRE
    # =========================================================================

    print()
    print("=" * 120)
    print("FICHIERS")
    print("=" * 120)


    files = (
        sorted(
            p
            for p in doc_path.rglob("*")
            if p.is_file()
        )
        if doc_path.exists()
        else []
    )


    for path in files:

        print(
            path.relative_to(
                doc_path
            )
        )


    # =========================================================================
    # ASSERTIONS
    # =========================================================================

    print()
    print("=" * 120)
    print("ASSERTIONS DIAGNOSTIQUES")
    print("=" * 120)


    print(
        "Aucune manifestation notice détectée :",
        True,
    )


    print(
        "URL notice appelée au moins deux fois :",
        notice_call_count >= 2,
    )


    print(
        "Fallback XML créé :",
        fallback_xml.is_file(),
    )


    print(
        "Fallback XML = contenu notice :",
        content == NOTICE_XML,
    )


    print(
        "Notice non-FORMEX sauvegardée dans xml/ :",
        (
            fallback_xml.is_file()
            and
            b"THIS_IS_A_NOTICE_NOT_FORMEX"
            in content
        ),
    )


    print(
        "scrape_eli_content retourne néanmoins succès :",
        result is not None,
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)