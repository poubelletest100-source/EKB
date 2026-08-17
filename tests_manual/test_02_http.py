from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules.http_client import build_session

session = build_session()
try:
    url = config.EURLEX_BASE_URL + "/"
    response = session.get(url, timeout=config.REQUEST_TIMEOUT)
    print("URL              :", response.url)
    print("HTTP status      :", response.status_code)
    print("Content-Type     :", response.headers.get("Content-Type"))
    print("Taille réponse   :", len(response.content))
    response.raise_for_status()
    print("TEST HTTP EUR-LEX: OK")
finally:
    session.close()
