from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules.http_client import build_session
from modules.rts_download import load_reference_excel

df = load_reference_excel(config.REF_FILE_PATH)

# Première ligne qui pointe vers finance.ec.europa.eu
row = df[
    df["URL_RTS"].astype(str).str.contains(
        "finance.ec.europa.eu",
        case=False,
        na=False,
    )
].iloc[0]

url = row["URL_RTS"]

print("CELEX            :", row["CELEX"])
print("URL testée       :", url)

session = build_session()

try:
    response = session.get(
        url,
        stream=True,
        timeout=config.DOWNLOAD_TIMEOUT,
        headers={
            "Accept": "application/pdf,application/octet-stream,*/*;q=0.8",
        },
    )

    print("HTTP status      :", response.status_code)
    print("URL finale       :", response.url)
    print("Content-Type     :", response.headers.get("Content-Type"))
    print("Content-Length   :", response.headers.get("Content-Length"))

    response.raise_for_status()

    first_bytes = next(
        response.iter_content(chunk_size=16),
        b"",
    )

    print("Premiers octets  :", first_bytes[:8])

    if first_bytes.startswith(b"%PDF-"):
        print("TEST FINANCE PDF : OK")
    else:
        print("TEST FINANCE PDF : REPONSE NON PDF")

finally:
    session.close()