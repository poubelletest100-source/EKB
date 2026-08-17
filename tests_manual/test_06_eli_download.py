from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules.http_client import build_session
from modules.rts_download import load_reference_excel
from modules.eli_scraper import find_eli, scrape_eli_content

df = load_reference_excel(config.REF_FILE_PATH)
row = df.iloc[0]

output_path = config.DATA_PATH / config.INPUTS_FOLDER

session = build_session()

try:
    print("CELEX :", row["CELEX"])
    print("Type  :", row["Type"])
    print("Year  :", row["Year"])
    print("Number:", row["Number"])
    print()

    eli_url = find_eli(
        row["Type"],
        int(row["Year"]),
        int(row["Number"]),
        session=session,
    )

    print("ELI   :", eli_url)

    if not eli_url:
        raise RuntimeError("Aucun ELI trouvé.")

    result = scrape_eli_content(
        eli_url,
        output_path=output_path,
        session=session,
    )

    print()
    print("Résultat :", result)

    if result:
        doc_dir = Path(result)

        print()
        print("=" * 70)
        print("CONTENU TÉLÉCHARGÉ")
        print("=" * 70)

        for folder_name in ("xml", "pdf", "html"):
            folder = doc_dir / folder_name

            print()
            print(folder_name.upper(), ":")

            if not folder.is_dir():
                print("  dossier absent")
                continue

            files = sorted(
                p
                for p in folder.rglob("*")
                if p.is_file()
            )

            if not files:
                print("  aucun fichier")
                continue

            for path in files:
                print(
                    " ",
                    path.name,
                    "-",
                    path.stat().st_size,
                    "octets",
                )

finally:
    session.close()