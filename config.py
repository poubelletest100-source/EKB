"""Configuration locale de la pipeline EKB RPC.

Le projet est supposé être installé dans :
C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc

Aucun chemin absolu n'est toutefois nécessaire : PROJECT_ROOT est calculé
à partir de l'emplacement de config.py.

Les secrets et paramètres réseau sensibles peuvent être fournis par variables
d'environnement plutôt que codés dans ce fichier.
"""
from __future__ import annotations

import os
from pathlib import Path


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


# ---------------------------------------------------------------------------
# 1. PROJET / FICHIERS
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent

# Fichier source demandé pour les tests.
REF_FILE_PATH = Path(
    os.getenv("EKB_REF_FILE", str(PROJECT_ROOT / "TEXTS_EURLEX.xlsx"))
)

# Toutes les sorties sont isolées dans ./data.
DATA_PATH = Path(
    os.getenv("EKB_DATA_PATH", str(PROJECT_ROOT / "data"))
)

RTS_PDF_FOLDER = "in_RTS"
INPUTS_FOLDER = "input"
OUTPUT_FOLDER = "output"

RTS_LINKS_FILE = DATA_PATH / "RTS_links.xlsx"
DOWNLOAD_MANIFEST_FILE = DATA_PATH / "download_manifest.json"

FILE_CLEANER_PATH = DATA_PATH
FILE_CLEANER_NAME = "NamedCharacterEntityReferencesHTML_XML.xlsx"


# ---------------------------------------------------------------------------
# 2. RECURSION
# ---------------------------------------------------------------------------

MAX_DEPTH = int(os.getenv("EKB_MAX_DEPTH", "4"))
RTS_DOWNLOAD_DEPTH = int(os.getenv("EKB_RTS_DOWNLOAD_DEPTH", "4"))
ELI_MAX_RECURSION = int(os.getenv("EKB_ELI_MAX_RECURSION", "3"))


# ---------------------------------------------------------------------------
# 3. HTTP / EUR-LEX
# ---------------------------------------------------------------------------

EURLEX_BASE_URL = "https://eur-lex.europa.eu"
ELI_BASE_URL = f"{EURLEX_BASE_URL}/eli"

HTTP_USER_AGENT = os.getenv(
    "EKB_USER_AGENT",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0.0.0 Safari/537.36",
)

HTTP_ACCEPT_LANGUAGE = os.getenv("EKB_ACCEPT_LANGUAGE", "en-GB,en;q=0.9")

HTTP_HEADERS = {
    "User-Agent": HTTP_USER_AGENT,
    "Accept-Language": HTTP_ACCEPT_LANGUAGE,
    "Accept": "*/*",
    "Connection": "keep-alive",
}

HTTP_CONNECT_TIMEOUT = int(os.getenv("EKB_CONNECT_TIMEOUT", "20"))
HTTP_READ_TIMEOUT = int(os.getenv("EKB_READ_TIMEOUT", "120"))
REQUEST_TIMEOUT = (HTTP_CONNECT_TIMEOUT, HTTP_READ_TIMEOUT)
DOWNLOAD_TIMEOUT = (
    int(os.getenv("EKB_DOWNLOAD_CONNECT_TIMEOUT", "20")),
    int(os.getenv("EKB_DOWNLOAD_READ_TIMEOUT", "180")),
)

HTTP_MAX_RETRIES = int(os.getenv("EKB_HTTP_MAX_RETRIES", "4"))
HTTP_BACKOFF_FACTOR = float(os.getenv("EKB_HTTP_BACKOFF", "1.5"))
HTTP_RETRY_STATUS = (429, 500, 502, 503, 504)

# True par défaut. Si ton entreprise injecte un certificat interne,
# renseigne EKB_CA_BUNDLE avec le chemin du .pem/.crt.
HTTP_VERIFY_SSL = _env_bool("EKB_VERIFY_SSL", True)
HTTP_CA_BUNDLE = os.getenv("EKB_CA_BUNDLE")

# Ne pas coder de proxy fictif. Si un proxy explicite est nécessaire :
#   set EKB_PROXY_URL=http://<username>:<password>@proxy:8080
# Sinon requests peut utiliser les variables système HTTP_PROXY / HTTPS_PROXY.
EXPLICIT_PROXY_URL = os.getenv("EKB_PROXY_URL")
PROXIES = (
    {"http": EXPLICIT_PROXY_URL, "https": EXPLICIT_PROXY_URL}
    if EXPLICIT_PROXY_URL
    else None
)


# ---------------------------------------------------------------------------
# 4. ELI
# ---------------------------------------------------------------------------

# None = date du jour.
REFERENCE_DATE = os.getenv("EKB_REFERENCE_DATE") or None


# ---------------------------------------------------------------------------
# 5. PARSING / CHUNKING
# ---------------------------------------------------------------------------

CHUNK_SIZE_MAX = int(os.getenv("EKB_CHUNK_SIZE", "1000"))
CHUNK_SIZE_OVERLAP = int(os.getenv("EKB_CHUNK_OVERLAP", "200"))
CHUNK_DICT = {
    "chunk_size": CHUNK_SIZE_MAX,
    "chunk_overlap": CHUNK_SIZE_OVERLAP,
}
METADATA_KEYS_FIRST = ["id", "Article_number", "Article_Title"]


# ---------------------------------------------------------------------------
# 6. CONFLUENCE
# ---------------------------------------------------------------------------

# Désactivé tant que les paramètres réels ne sont pas renseignés.
CONFLUENCE_ENABLED = _env_bool("EKB_CONFLUENCE_ENABLED", False)
CONFLUENCE_URL = os.getenv("EKB_CONFLUENCE_URL", "")
CONFLUENCE_SPACE_KEY = os.getenv("EKB_CONFLUENCE_SPACE_KEY", "")
CONFLUENCE_ROOT_TITLE = os.getenv("EKB_CONFLUENCE_ROOT_TITLE", "Homepage")
CONFLUENCE_USER = os.getenv("EKB_CONFLUENCE_USER", "")
CONFLUENCE_PASSWORD = os.getenv("EKB_CONFLUENCE_PASSWORD", "")
CONFLUENCE_USER_SUFFIX = os.getenv("EKB_CONFLUENCE_USER_SUFFIX", "")
CONFLUENCE_VERIFY_SSL = _env_bool("EKB_CONFLUENCE_VERIFY_SSL", True)


# ---------------------------------------------------------------------------
# 7. PARALLELISATION
# ---------------------------------------------------------------------------

N_JOBS = int(os.getenv("EKB_N_JOBS", "-1"))
JOBLIB_VERBOSE = int(os.getenv("EKB_JOBLIB_VERBOSE", "10"))


def ensure_directories() -> None:
    """Crée l'arborescence locale attendue."""
    DATA_PATH.mkdir(parents=True, exist_ok=True)
    (DATA_PATH / RTS_PDF_FOLDER).mkdir(parents=True, exist_ok=True)
    (DATA_PATH / INPUTS_FOLDER).mkdir(parents=True, exist_ok=True)
    (DATA_PATH / OUTPUT_FOLDER).mkdir(parents=True, exist_ok=True)


def validate_config(require_excel: bool = True) -> list[str]:
    """Retourne la liste des problèmes de configuration détectés."""
    problems: list[str] = []

    if require_excel and not REF_FILE_PATH.is_file():
        problems.append(f"Fichier Excel introuvable : {REF_FILE_PATH}")

    if MAX_DEPTH < 1:
        problems.append("MAX_DEPTH doit être >= 1.")

    if RTS_DOWNLOAD_DEPTH < 1:
        problems.append("RTS_DOWNLOAD_DEPTH doit être >= 1.")

    if CHUNK_SIZE_OVERLAP >= CHUNK_SIZE_MAX:
        problems.append("CHUNK_SIZE_OVERLAP doit être inférieur à CHUNK_SIZE_MAX.")

    if CONFLUENCE_ENABLED:
        required = {
            "EKB_CONFLUENCE_URL": CONFLUENCE_URL,
            "EKB_CONFLUENCE_SPACE_KEY": CONFLUENCE_SPACE_KEY,
            "EKB_CONFLUENCE_USER": CONFLUENCE_USER,
            "EKB_CONFLUENCE_PASSWORD": CONFLUENCE_PASSWORD,
        }
        missing = [name for name, value in required.items() if not value]
        if missing:
            problems.append(
                "Confluence activé mais paramètres manquants : " + ", ".join(missing)
            )

    return problems
