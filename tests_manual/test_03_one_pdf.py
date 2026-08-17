from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules.http_client import build_session
from modules.rts_download import load_reference_excel, download_rts_pdf

df = load_reference_excel(config.REF_FILE_PATH)
row = df.iloc[0]

out_dir = config.DATA_PATH / config.RTS_PDF_FOLDER
session = build_session()

try:
    print("CELEX :", row["CELEX"])
    print("URL   :", row["URL_RTS"])
    result = download_rts_pdf(
        row["URL_RTS"],
        row["filename"],
        out_dir,
        session=session,
    )
    print("Résultat :", result)
    if result not in {"Not Found", "NA"}:
        path = out_dir / result
        print("Fichier :", path)
        print("Taille  :", path.stat().st_size, "octets")
finally:
    session.close()
