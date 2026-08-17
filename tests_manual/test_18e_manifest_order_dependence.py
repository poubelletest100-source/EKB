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
print("TEST 18e — DEPENDANCE DU MANIFEST A L'ORDRE DES SEEDS")
print("=" * 120)


A_URL = "https://example.test/A.pdf"
B_URL = "https://example.test/B.pdf"

X_URL = (
    "https://eur-lex.europa.eu/legal-content/EN/TXT/"
    "?uri=CELEX:32014R0530"
)


GRAPH = {
    A_URL: {X_URL},
    B_URL: {X_URL},
    X_URL: set(),
}


class FakeSession:

    def close(self):
        pass


old_build_session = rts_download.build_session
old_download = rts_download.download_rts_pdf
old_extract_all = rts_download._extract_all_links_from_pdf
old_probable = rts_download._is_probable_pdf_link
old_transform = rts_download._transform_eurlex_txt_to_pdf_url
old_rts_links_file = config.RTS_LINKS_FILE


def execute(label, rows):

    print()
    print("=" * 120)
    print(label)
    print("=" * 120)


    with tempfile.TemporaryDirectory() as tmp:

        root = Path(tmp)
        data_path = root / "data"
        data_path.mkdir()

        config.RTS_LINKS_FILE = (
            data_path / "RTS_links.xlsx"
        )


        filename_to_url = {}
        download_calls = []


        def fake_build_session(proxies=None):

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

            filename_to_url[filename] = str(url)

            download_calls.append(
                (
                    str(url),
                    filename,
                )
            )

            path = Path(path_to_save) / filename

            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            path.write_bytes(
                b"%PDF-1.4\n"
            )

            return filename


        def fake_extract(
            filename,
            path_to_load,
        ):

            url = filename_to_url.get(
                str(filename)
            )

            return set(
                GRAPH.get(
                    url,
                    set(),
                )
            )


        rts_download.build_session = fake_build_session
        rts_download.download_rts_pdf = fake_download
        rts_download._extract_all_links_from_pdf = fake_extract
        rts_download._is_probable_pdf_link = lambda link: True
        rts_download._transform_eurlex_txt_to_pdf_url = lambda link: link


        source_df = pd.DataFrame(
            rows
        )


        result = (
            rts_download.process_rts_documents(
                source_df,
                proxies={},
                data_path=data_path,
                recursive_depth=2,
            )
        )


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


        children_by_seed = {}


        for doc in manifest[
            "documents"
        ]:

            children_by_seed[
                doc["filename"]
            ] = [
                child["source_url"]
                for child
                in doc.get(
                    "children",
                    []
                )
            ]


        print(
            "Children :",
            children_by_seed,
        )


        print(
            "Downloads X :",
            sum(
                1
                for url, _
                in download_calls
                if url == X_URL
            ),
        )


        return {
            "children": children_by_seed,
            "downloads": download_calls,
            "result": result,
        }


try:

    rows_ab = [
        {
            "CELEX": "32013L0036",
            "Type": "Directive",
            "Year": 2013,
            "Number": 36,
            "URL_RTS": A_URL,
            "filename": "32013L0036.pdf",
        },
        {
            "CELEX": "32013R0575",
            "Type": "Regulation",
            "Year": 2013,
            "Number": 575,
            "URL_RTS": B_URL,
            "filename": "32013R0575.pdf",
        },
    ]


    rows_ba = list(
        reversed(
            rows_ab
        )
    )


    ab = execute(
        "ORDRE A PUIS B",
        rows_ab,
    )


    ba = execute(
        "ORDRE B PUIS A",
        rows_ba,
    )


    print()
    print("=" * 120)
    print("ASSERTIONS")
    print("=" * 120)


    print(
        "AB : A conserve X :",
        X_URL
        in ab[
            "children"
        ].get(
            "32013L0036.pdf",
            [],
        ),
    )


    print(
        "AB : B conserve X :",
        X_URL
        in ab[
            "children"
        ].get(
            "32013R0575.pdf",
            [],
        ),
    )


    print(
        "BA : A conserve X :",
        X_URL
        in ba[
            "children"
        ].get(
            "32013L0036.pdf",
            [],
        ),
    )


    print(
        "BA : B conserve X :",
        X_URL
        in ba[
            "children"
        ].get(
            "32013R0575.pdf",
            [],
        ),
    )


    print(
        "Manifest change avec l'ordre :",
        ab["children"]
        != ba["children"],
    )


finally:

    rts_download.build_session = old_build_session
    rts_download.download_rts_pdf = old_download
    rts_download._extract_all_links_from_pdf = old_extract_all
    rts_download._is_probable_pdf_link = old_probable
    rts_download._transform_eurlex_txt_to_pdf_url = old_transform
    config.RTS_LINKS_FILE = old_rts_links_file


print()
print("=" * 120)
print("FIN")
print("=" * 120)