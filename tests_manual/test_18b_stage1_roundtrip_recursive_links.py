from pathlib import Path
import sys
import json
import tempfile

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import main
import modules.rts_download as rts_download


print("=" * 120)
print("TEST 18b — STAGE1 PERSISTENCE + RELATIONS RECURSIVES")
print("=" * 120)


# =============================================================================
# GRAPHE SYNTHETIQUE
#
# SOURCE -> B -> C -> D
#
# Avec recursive_depth=3 :
# - B doit être découvert/téléchargé à depth 2
# - C doit être découvert/téléchargé à depth 3
# - D ne doit pas être téléchargé
#
# Question principale :
# C apparaît-il aussi dans RTS_links.xlsx ?
# =============================================================================

SEED_URL = "https://example.test/source.pdf"

B_URL = (
    "https://eur-lex.europa.eu/legal-content/EN/TXT/"
    "?uri=CELEX:32014R0530"
)

C_URL = (
    "https://eur-lex.europa.eu/legal-content/EN/TXT/"
    "?uri=CELEX:32017R1486"
)

D_URL = (
    "https://eur-lex.europa.eu/legal-content/EN/TXT/"
    "?uri=CELEX:32018R0688"
)


GRAPH = {
    SEED_URL: {B_URL},
    B_URL: {C_URL},
    C_URL: {D_URL},
    D_URL: set(),
}


SOURCE_FILENAME = "32013L0036.pdf"


# =============================================================================
# PRECHECK PARSING CELEX
# =============================================================================

print()
print("=" * 120)
print("PRECHECK _parse_celex_links")
print("=" * 120)


for url in [
    B_URL,
    C_URL,
    D_URL,
]:

    parsed = rts_download._parse_celex_links(
        {url}
    )

    print()
    print(url)
    print(parsed)


# =============================================================================
# FAKE SESSION
# =============================================================================

class FakeSession:

    def close(self):
        pass


# =============================================================================
# SAUVEGARDE RUNTIME
# =============================================================================

old_build_session = rts_download.build_session
old_download = rts_download.download_rts_pdf
old_extract_all = rts_download._extract_all_links_from_pdf
old_probable = rts_download._is_probable_pdf_link
old_transform = rts_download._transform_eurlex_txt_to_pdf_url

old_rts_links_file = config.RTS_LINKS_FILE


# =============================================================================
# EXECUTION
# =============================================================================

with tempfile.TemporaryDirectory() as tmp:

    root = Path(tmp)

    data_path = (
        root
        / "data"
    )

    data_path.mkdir(
        parents=True,
        exist_ok=True,
    )


    output_excel = (
        data_path
        / "RTS_links.xlsx"
    )


    # -------------------------------------------------------------------------
    # Mapping fichier téléchargé -> URL d'origine
    # -------------------------------------------------------------------------

    filename_to_url = {}

    download_calls = []


    def fake_build_session(
        proxies=None,
    ):

        return FakeSession()


    def fake_download(
        url,
        name,
        path_to_save,
        proxies=None,
        timeout=None,
        session=None,
    ):

        filename = (
            str(name)
            if str(name).lower().endswith(".pdf")
            else f"{name}.pdf"
        )


        download_calls.append(
            (
                str(url),
                filename,
            )
        )


        filename_to_url[
            filename
        ] = str(url)


        # Crée un PDF factice minimal.
        # Sa lecture réelle n'est pas nécessaire car
        # _extract_all_links_from_pdf est mocké.
        path = (
            Path(path_to_save)
            / filename
        )

        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        path.write_bytes(
            b"%PDF-1.4\n"
        )


        return filename


    def fake_extract_all_links(
        filename,
        path_to_load,
    ):

        url = filename_to_url.get(
            str(filename)
        )

        links = GRAPH.get(
            url,
            set(),
        )


        print(
            "[FAKE PDF LINKS]",
            filename,
            "URL=",
            url,
            "->",
            sorted(links),
        )


        return set(
            links
        )


    try:

        # ---------------------------------------------------------------------
        # Runtime patch
        # ---------------------------------------------------------------------

        rts_download.build_session = (
            fake_build_session
        )

        rts_download.download_rts_pdf = (
            fake_download
        )

        rts_download._extract_all_links_from_pdf = (
            fake_extract_all_links
        )

        # Tous nos liens synthétiques sont acceptés comme candidats PDF.
        rts_download._is_probable_pdf_link = (
            lambda link: True
        )

        # Empêche toute transformation de notre URL synthétique.
        rts_download._transform_eurlex_txt_to_pdf_url = (
            lambda link: link
        )


        config.RTS_LINKS_FILE = (
            output_excel
        )


        # ---------------------------------------------------------------------
        # SOURCE DATAFRAME
        # ---------------------------------------------------------------------

        source_df = pd.DataFrame(
            [
                {
                    "CELEX": "32013L0036",
                    "Type": "Directive",
                    "Year": 2013,
                    "Number": 36,
                    "URL_RTS": SEED_URL,
                    "filename": SOURCE_FILENAME,
                    "Business_column": "KEEP_ME",
                }
            ]
        )


        print()
        print("=" * 120)
        print("SOURCE DATAFRAME")
        print("=" * 120)

        print(
            source_df.to_string(
                index=False
            )
        )


        # ---------------------------------------------------------------------
        # VRAIE FONCTION process_rts_documents
        # ---------------------------------------------------------------------

        result_df = (
            rts_download.process_rts_documents(
                source_df,
                proxies={},
                data_path=data_path,
                source_excel_path=(
                    root
                    / "TEXTS_EURLEX.xlsx"
                ),
                recursive_depth=3,
            )
        )


        print()
        print("=" * 120)
        print("RESULTAT MEMOIRE")
        print("=" * 120)

        print(
            result_df.to_string(
                index=False
            )
        )


        # ---------------------------------------------------------------------
        # FICHIERS CREES
        # ---------------------------------------------------------------------

        print()
        print("=" * 120)
        print("FICHIERS CREES")
        print("=" * 120)


        for path in sorted(
            data_path.rglob("*")
        ):

            if path.is_file():

                print(
                    path.relative_to(
                        data_path
                    )
                )


        print()
        print(
            "RTS_links.xlsx existe :",
            output_excel.is_file(),
        )


        # ---------------------------------------------------------------------
        # ROUND TRIP EXCEL
        # ---------------------------------------------------------------------

        excel_df = pd.read_excel(
            output_excel,
            engine="openpyxl",
        )


        print()
        print("=" * 120)
        print("ROUND TRIP EXCEL")
        print("=" * 120)

        print(
            excel_df.to_string(
                index=False
            )
        )


        print()
        print(
            "Colonnes :",
            excel_df.columns.tolist(),
        )


        # ---------------------------------------------------------------------
        # RELECTURE PAR LE VRAI main._load_step1_result
        # ---------------------------------------------------------------------

        reloaded_df = (
            main._load_step1_result()
        )


        print()
        print("=" * 120)
        print("RELECTURE main._load_step1_result")
        print("=" * 120)

        print(
            reloaded_df.to_string(
                index=False
            )
        )


        # ---------------------------------------------------------------------
        # MANIFEST
        # ---------------------------------------------------------------------

        manifest_path = (
            data_path
            / Path(
                config.DOWNLOAD_MANIFEST_FILE
            ).name
        )


        print()
        print("=" * 120)
        print("MANIFEST")
        print("=" * 120)

        print(
            "Manifest existe :",
            manifest_path.is_file(),
        )


        if manifest_path.is_file():

            manifest = json.loads(
                manifest_path.read_text(
                    encoding="utf-8"
                )
            )

            manifest_text = json.dumps(
                manifest,
                ensure_ascii=False,
                indent=2,
            )


            print(
                manifest_text
            )

        else:

            manifest = {}

            manifest_text = ""


        # ---------------------------------------------------------------------
        # TELECHARGEMENTS
        # ---------------------------------------------------------------------

        print()
        print("=" * 120)
        print("DOWNLOAD CALLS")
        print("=" * 120)


        for call in download_calls:

            print(
                call
            )


        downloaded_urls = {
            url
            for url, _
            in download_calls
        }


        print()
        print(
            "B téléchargé :",
            B_URL in downloaded_urls,
        )

        print(
            "C téléchargé :",
            C_URL in downloaded_urls,
        )

        print(
            "D téléchargé :",
            D_URL in downloaded_urls,
        )


        # ---------------------------------------------------------------------
        # CELEX PRESENTS DANS LE DATAFRAME
        # ---------------------------------------------------------------------

        if (
            "Related_to_CELEX"
            in result_df.columns
        ):

            memory_related = {
                str(value)
                for value
                in result_df[
                    "Related_to_CELEX"
                ].dropna()
            }

        else:

            memory_related = set()


        if (
            "Related_to_CELEX"
            in excel_df.columns
        ):

            excel_related = {
                str(value)
                for value
                in excel_df[
                    "Related_to_CELEX"
                ].dropna()
            }

        else:

            excel_related = set()


        if (
            "Related_to_CELEX"
            in reloaded_df.columns
        ):

            reloaded_related = {
                str(value)
                for value
                in reloaded_df[
                    "Related_to_CELEX"
                ].dropna()
            }

        else:

            reloaded_related = set()


        print()
        print("=" * 120)
        print("RELATIONS DANS LES DIFFERENTS ARTEFACTS")
        print("=" * 120)

        print(
            "Mémoire :",
            sorted(
                memory_related
            ),
        )

        print(
            "Excel :",
            sorted(
                excel_related
            ),
        )

        print(
            "_load_step1_result :",
            sorted(
                reloaded_related
            ),
        )


        # ---------------------------------------------------------------------
        # PRESENCE DANS MANIFEST
        # ---------------------------------------------------------------------

        print()
        print("=" * 120)
        print("PRESENCE CELEX DANS LE MANIFEST")
        print("=" * 120)


        for celex in [
            "32014R0530",
            "32017R1486",
            "32018R0688",
        ]:

            print(
                celex,
                "->",
                celex
                in manifest_text,
            )


        # ---------------------------------------------------------------------
        # CONSERVATION COLONNE METIER
        # ---------------------------------------------------------------------

        business_preserved = (
            "Business_column"
            in excel_df.columns
            and excel_df[
                "Business_column"
            ].iloc[0]
            == "KEEP_ME"
        )


        # ---------------------------------------------------------------------
        # ASSERTIONS DIAGNOSTIQUES
        # ---------------------------------------------------------------------

        print()
        print("=" * 120)
        print("ASSERTIONS DIAGNOSTIQUES")
        print("=" * 120)


        print(
            "RTS_links.xlsx créé :",
            output_excel.is_file(),
        )


        print(
            "B relation directe présente mémoire :",
            "32014R0530"
            in memory_related,
        )

        print(
            "B relation directe présente Excel :",
            "32014R0530"
            in excel_related,
        )

        print(
            "B relation directe présente après reprise :",
            "32014R0530"
            in reloaded_related,
        )


        print(
            "C téléchargé récursivement :",
            C_URL
            in downloaded_urls,
        )

        print(
            "C présent dans manifest :",
            "32017R1486"
            in manifest_text,
        )

        print(
            "C présent dans RTS_links mémoire :",
            "32017R1486"
            in memory_related,
        )

        print(
            "C présent dans RTS_links Excel :",
            "32017R1486"
            in excel_related,
        )

        print(
            "C présent après reprise Stage2 :",
            "32017R1486"
            in reloaded_related,
        )


        print(
            "D non téléchargé à recursive_depth=3 :",
            D_URL
            not in downloaded_urls,
        )


        print(
            "Colonne métier conservée :",
            business_preserved,
        )


    finally:

        # ---------------------------------------------------------------------
        # RESTAURATION
        # ---------------------------------------------------------------------

        rts_download.build_session = (
            old_build_session
        )

        rts_download.download_rts_pdf = (
            old_download
        )

        rts_download._extract_all_links_from_pdf = (
            old_extract_all
        )

        rts_download._is_probable_pdf_link = (
            old_probable
        )

        rts_download._transform_eurlex_txt_to_pdf_url = (
            old_transform
        )

        config.RTS_LINKS_FILE = (
            old_rts_links_file
        )


print()
print("=" * 120)
print("FIN")
print("=" * 120)