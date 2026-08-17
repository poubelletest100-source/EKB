from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules.http_client import build_session
from modules.rts_download import load_reference_excel
from modules.eli_scraper import find_eli

df = load_reference_excel(config.REF_FILE_PATH)
row = df.iloc[0]

session = build_session()
try:
    eli = find_eli(
        row["Type"],
        int(row["Year"]),
        int(row["Number"]),
        session=session,
    )
    print("CELEX :", row["CELEX"])
    print("Type  :", row["Type"])
    print("ELI   :", eli)
finally:
    session.close()
