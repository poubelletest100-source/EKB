from pathlib import Path
import sys
import json
import tempfile

import pandas as pd
import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import main
import modules.eli_scraper as eli_scraper
import modules.chunking as chunking


print("=" * 120)
print("TEST 19j — PIPELINE TRUE AVEC COUVERTURE SEMANTIQUE NULLE")
print("=" * 120)


# =============================================================================
# DONNEES SYNTHETIQUES
# =============================================================================

CELEX = "32013R0575"

ELI_URL = (
    "https://example.test/eli/reg/2013/575"
)

NOTICE_URL = (
    f"{config.EURLEX_BASE_URL}"
    f"/legal-content/EN/TXT/XML/"
    f"?uri=CELEX:{CELEX}"
)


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


# =============================================================================
# FAKE HTTP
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
                f"HTTP {self.status_code} synthetic"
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

            return FakeResponse(
                text=ELI_HTML,
                content=ELI_HTML.encode(
                    "utf-8"
                ),
            )


        # ---------------------------------------------------------------------
        # NOTICE XML
        #
        # Cette même URL sera appelée :
        # - une fois comme notice
        # - une fois comme fallback XML
        # ---------------------------------------------------------------------

        if url == NOTICE_URL:

            return FakeResponse(
                text=NOTICE_XML.decode(
                    "utf-8"
                ),
                content=NOTICE_XML,
            )


        # ---------------------------------------------------------------------
        # FALLBACK PDF / HTML
        # ---------------------------------------------------------------------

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
# JOBLIB ELI EN MODE SYNCHRONE
#
# Cela permet aux patches réseau synthétiques de rester actifs.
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
# SAUVEGARDES
# =============================================================================

old_data_path = (
    config.DATA_PATH
)

old_validate = (
    config.validate_config
)

old_ensure = (
    config.ensure_directories
)

old_load = (
    main._load_step1_result
)


old_build_session = (
    eli_scraper.build_session
)

old_find_eli = (
    eli_scraper.find_eli
)

old_parallel = (
    eli_scraper.Parallel
)

old_delayed = (
    eli_scraper.delayed
)


old_recursive = (
    chunking.run_recursive_references
)


# =============================================================================
# EXECUTION
# =============================================================================

with tempfile.TemporaryDirectory() as tmp:

    root = Path(tmp)

    data_path = (
        root
        / "data"
    )

    input_path = (
        data_path
        / config.INPUTS_FOLDER
    )


    # =========================================================================
    # SOURCE STAGE1 SYNTHETIQUE
    # =========================================================================

    df_links = pd.DataFrame(
        [
            {
                "CELEX": CELEX,
                "Type": "Regulation",
                "Year": 2013,
                "Number": 575,
            }
        ]
    )


    session = FakeSession()


    # =========================================================================
    # PATCHES
    # =========================================================================

    def fake_validate(
        require_excel=True,
    ):

        return []


    def fake_ensure():

        input_path.mkdir(
            parents=True,
            exist_ok=True,
        )


    def fake_load():

        return df_links.copy()


    def fake_build_session(
        proxies=None,
    ):

        return session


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


    recursive_calls = []


    def fake_recursive(
        proxies=None,
        max_depth=None,
    ):

        recursive_calls.append(
            (
                proxies,
                max_depth,
            )
        )

        return {
            "disabled_for_test": True,
        }


    try:

        # ---------------------------------------------------------------------
        # CONFIG TEMPORAIRE
        # ---------------------------------------------------------------------

        config.DATA_PATH = (
            data_path
        )

        config.validate_config = (
            fake_validate
        )

        config.ensure_directories = (
            fake_ensure
        )


        # ---------------------------------------------------------------------
        # MAIN
        # ---------------------------------------------------------------------

        main._load_step1_result = (
            fake_load
        )


        # ---------------------------------------------------------------------
        # ELI
        # ---------------------------------------------------------------------

        eli_scraper.build_session = (
            fake_build_session
        )

        eli_scraper.find_eli = (
            fake_find_eli
        )

        eli_scraper.Parallel = (
            FakeParallel
        )

        eli_scraper.delayed = (
            fake_delayed
        )


        # ---------------------------------------------------------------------
        # STAGE4 :
        # seul le réseau récursif est neutralisé
        # ---------------------------------------------------------------------

        chunking.run_recursive_references = (
            fake_recursive
        )


        # =====================================================================
        # PIPELINE REEL Stage2 -> Stage3 -> Stage4
        # =====================================================================

        print()
        print("=" * 120)
        print("EXECUTION PIPELINE")
        print("=" * 120)


        pipeline_result = (
            main.run_pipeline(
                from_step=2,
                max_documents=None,
                with_confluence=False,
            )
        )


        # =====================================================================
        # ARTEFACTS
        # =====================================================================

        reg_path = (
            input_path
            / CELEX
        )


        xml_file = (
            reg_path
            / "xml"
            / f"{CELEX}.xml"
        )


        json_file = (
            reg_path
            / "json"
            / f"{CELEX}.json"
        )


        chunked_file = (
            reg_path
            / "json"
            / f"{CELEX}_chunked.json"
        )


        # =====================================================================
        # LECTURE
        # =====================================================================

        xml_content = (
            xml_file.read_bytes()
            if xml_file.is_file()
            else b""
        )


        json_payload = (
            json.loads(
                json_file.read_text(
                    encoding="utf-8"
                )
            )
            if json_file.is_file()
            else None
        )


        chunk_payload = (
            json.loads(
                chunked_file.read_text(
                    encoding="utf-8"
                )
            )
            if chunked_file.is_file()
            else None
        )


        # =====================================================================
        # RESULTATS
        # =====================================================================

        print()
        print("=" * 120)
        print("RESULTATS")
        print("=" * 120)


        print(
            "run_pipeline :",
            pipeline_result,
        )


        print(
            "XML fallback existe :",
            xml_file.is_file(),
        )

        print(
            "XML fallback est la notice :",
            xml_content
            == NOTICE_XML,
        )


        print(
            "JSON existe :",
            json_file.is_file(),
        )

        print(
            "JSON payload :",
            json_payload,
        )


        print(
            "Chunked existe :",
            chunked_file.is_file(),
        )

        print(
            "Chunk payload :",
            chunk_payload,
        )


        print(
            "Nombre chunks :",
            (
                len(
                    chunk_payload
                )
                if isinstance(
                    chunk_payload,
                    list,
                )
                else None
            ),
        )


        # =====================================================================
        # HTTP
        # =====================================================================

        print()
        print("=" * 120)
        print("HTTP SYNTHETIQUE")
        print("=" * 120)


        for index, url in enumerate(
            session.calls,
            start=1,
        ):

            print(
                index,
                url,
            )


        notice_calls = sum(
            1
            for url in session.calls
            if url == NOTICE_URL
        )


        print()
        print(
            "Nombre appels notice XML :",
            notice_calls,
        )


        # =====================================================================
        # INVENTAIRE
        # =====================================================================

        print()
        print("=" * 120)
        print("FICHIERS PRODUITS")
        print("=" * 120)


        if reg_path.exists():

            for path in sorted(
                p
                for p in reg_path.rglob("*")
                if p.is_file()
            ):

                print(
                    path.relative_to(
                        reg_path
                    )
                )


        # =====================================================================
        # ASSERTIONS
        # =====================================================================

        print()
        print("=" * 120)
        print("ASSERTIONS DIAGNOSTIQUES")
        print("=" * 120)


        print(
            "Pipeline retourne True :",
            pipeline_result is True,
        )


        print(
            "Notice XML stockée comme document :",
            (
                xml_file.is_file()
                and
                xml_content
                == NOTICE_XML
            ),
        )


        print(
            "JSON vide produit :",
            json_payload == [],
        )


        print(
            "_chunked.json vide produit :",
            chunk_payload == [],
        )


        print(
            "0 chunk dans le corpus :",
            (
                isinstance(
                    chunk_payload,
                    list,
                )
                and
                len(
                    chunk_payload
                )
                == 0
            ),
        )


        print(
            "Notice appelée deux fois :",
            notice_calls == 2,
        )


        print(
            "Récursion Stage4 atteinte :",
            len(
                recursive_calls
            )
            == 1,
        )


        print(
            "Pipeline=True avec 0 contenu sémantique :",
            (
                pipeline_result is True
                and
                json_payload == []
                and
                chunk_payload == []
            ),
        )


    finally:

        # ---------------------------------------------------------------------
        # RESTAURATION
        # ---------------------------------------------------------------------

        config.DATA_PATH = (
            old_data_path
        )

        config.validate_config = (
            old_validate
        )

        config.ensure_directories = (
            old_ensure
        )

        main._load_step1_result = (
            old_load
        )


        eli_scraper.build_session = (
            old_build_session
        )

        eli_scraper.find_eli = (
            old_find_eli
        )

        eli_scraper.Parallel = (
            old_parallel
        )

        eli_scraper.delayed = (
            old_delayed
        )


        chunking.run_recursive_references = (
            old_recursive
        )


print()
print("=" * 120)
print("FIN")
print("=" * 120)