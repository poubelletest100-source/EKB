from pathlib import Path
import sys
import json
import tempfile

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.rts_download as rts_download


print("=" * 120)
print("TEST 18d — DEDUPLICATION URL / PROVENANCE MULTI-PARENT")
print("=" * 120)


# =============================================================================
# GRAPHE
#
# A -> X
# B -> X
#
# Objectif :
# - X ne doit être téléchargé qu'une seule fois ;
# - mais le manifest devrait idéalement conserver A->X ET B->X.
# =============================================================================

A_URL = "https://example.test/A.pdf"
B_URL = "https://example.test/B.pdf"

X_URL = (
    "https://eur-lex.europa.eu/legal-content/EN/TXT/"
    "?uri=CELEX:32014R0530"
)


A_FILENAME = "32013L0036.pdf"
B_FILENAME = "32013R0575.pdf"


GRAPH = {
    A_URL: {X_URL},
    B_URL: {X_URL},
    X_URL: set(),
}


# =============================================================================
# FAKE SESSION
# =============================================================================

class FakeSession:

    def close(self):
        pass


# =============================================================================
# SAUVEGARDES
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

    data_path = root / "data"
    data_path.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_excel = (
        data_path
        / "RTS_links.xlsx"
    )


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
            "[FAKE LINKS]",
            filename,
            "URL=",
            url,
            "->",
            sorted(
                links
            ),
        )


        return set(
            links
        )


    try:

        rts_download.build_session = (
            fake_build_session
        )

        rts_download.download_rts_pdf = (
            fake_download
        )

        rts_download._extract_all_links_from_pdf = (
            fake_extract_all_links
        )

        rts_download._is_probable_pdf_link = (
            lambda link: True
        )

        rts_download._transform_eurlex_txt_to_pdf_url = (
            lambda link: link
        )


        config.RTS_LINKS_FILE = (
            output_excel
        )


        # =====================================================================
        # DEUX DOCUMENTS SOURCE
        # =====================================================================

        source_df = pd.DataFrame(
            [
                {
                    "CELEX": "32013L0036",
                    "Type": "Directive",
                    "Year": 2013,
                    "Number": 36,
                    "URL_RTS": A_URL,
                    "filename": A_FILENAME,
                },
                {
                    "CELEX": "32013R0575",
                    "Type": "Regulation",
                    "Year": 2013,
                    "Number": 575,
                    "URL_RTS": B_URL,
                    "filename": B_FILENAME,
                },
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


        # =====================================================================
        # VRAIE FONCTION
        # =====================================================================

        result_df = (
            rts_download.process_rts_documents(
                source_df,
                proxies={},
                data_path=data_path,
                source_excel_path=(
                    root
                    / "TEXTS_EURLEX.xlsx"
                ),
                recursive_depth=2,
            )
        )


        print()
        print("=" * 120)
        print("RESULTAT DATAFRAME")
        print("=" * 120)

        print(
            result_df.to_string(
                index=False
            )
        )


        # =====================================================================
        # MANIFEST
        # =====================================================================

        manifest_path = (
            data_path
            / Path(
                config.DOWNLOAD_MANIFEST_FILE
            ).name
        )


        manifest = json.loads(
            manifest_path.read_text(
                encoding="utf-8"
            )
        )


        print()
        print("=" * 120)
        print("MANIFEST")
        print("=" * 120)

        print(
            json.dumps(
                manifest,
                ensure_ascii=False,
                indent=2,
            )
        )


        # =====================================================================
        # DOWNLOADS
        # =====================================================================

        print()
        print("=" * 120)
        print("DOWNLOAD CALLS")
        print("=" * 120)


        for call in download_calls:

            print(
                call
            )


        x_download_calls = [
            call
            for call in download_calls
            if call[0] == X_URL
        ]


        # =====================================================================
        # EXTRACTION DES ENFANTS PAR SOURCE
        # =====================================================================

        documents = (
            manifest.get(
                "documents",
                []
            )
        )


        children_by_seed = {}


        for document in documents:

            filename = document.get(
                "filename"
            )

            children = document.get(
                "children",
                []
            )


            children_by_seed[
                filename
            ] = [
                child.get(
                    "source_url"
                )
                for child
                in children
            ]


        print()
        print("=" * 120)
        print("CHILDREN PAR SEED")
        print("=" * 120)


        for filename, children in (
            children_by_seed.items()
        ):

            print(
                filename,
                "->",
                children,
            )


        a_has_x = (
            X_URL
            in children_by_seed.get(
                A_FILENAME,
                [],
            )
        )


        b_has_x = (
            X_URL
            in children_by_seed.get(
                B_FILENAME,
                [],
            )
        )


        # =====================================================================
        # RTS_LINKS
        #
        # Important :
        # extract_links() est appelé indépendamment sur chaque seed,
        # donc le DataFrame peut potentiellement garder les deux relations
        # même si le manifest récursif n'en garde qu'une.
        # =====================================================================

        related_by_source = {}


        if (
            "Related_to_CELEX"
            in result_df.columns
        ):

            for _, row in result_df.iterrows():

                source_celex = str(
                    row[
                        "CELEX"
                    ]
                )

                related = row.get(
                    "Related_to_CELEX"
                )


                if pd.notna(
                    related
                ):

                    related_by_source.setdefault(
                        source_celex,
                        set(),
                    ).add(
                        str(
                            related
                        )
                    )


        print()
        print("=" * 120)
        print("RELATIONS RTS_LINKS PAR SOURCE")
        print("=" * 120)


        for source_celex, relations in (
            related_by_source.items()
        ):

            print(
                source_celex,
                "->",
                sorted(
                    relations
                ),
            )


        # =====================================================================
        # STATS DU MANIFEST
        # =====================================================================

        print()
        print("=" * 120)
        print("RECURSIVE STATS PAR SOURCE")
        print("=" * 120)


        for document in documents:

            print(
                document.get(
                    "filename"
                ),
                "->",
                document.get(
                    "recursive_stats"
                ),
            )


        # =====================================================================
        # ASSERTIONS
        # =====================================================================

        print()
        print("=" * 120)
        print("ASSERTIONS DIAGNOSTIQUES")
        print("=" * 120)


        print(
            "X téléchargé exactement une fois :",
            len(
                x_download_calls
            )
            == 1,
        )


        print(
            "Manifest conserve A -> X :",
            a_has_x,
        )


        print(
            "Manifest conserve B -> X :",
            b_has_x,
        )


        print(
            "Manifest conserve les deux provenances :",
            a_has_x
            and b_has_x,
        )


        print(
            "RTS_links conserve A -> X :",
            "32014R0530"
            in related_by_source.get(
                "32013L0036",
                set(),
            ),
        )


        print(
            "RTS_links conserve B -> X :",
            "32014R0530"
            in related_by_source.get(
                "32013R0575",
                set(),
            ),
        )


        print(
            "RTS_links conserve les deux relations directes :",
            (
                "32014R0530"
                in related_by_source.get(
                    "32013L0036",
                    set(),
                )
                and
                "32014R0530"
                in related_by_source.get(
                    "32013R0575",
                    set(),
                )
            ),
        )


    finally:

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