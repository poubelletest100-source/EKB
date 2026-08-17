from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config

print("PROJECT_ROOT        =", config.PROJECT_ROOT)
print("REF_FILE_PATH       =", config.REF_FILE_PATH)
print("Excel existe        =", config.REF_FILE_PATH.is_file())
print("DATA_PATH           =", config.DATA_PATH)
print("PROXY explicite     =", config.PROXIES)
print("VERIFY SSL          =", config.HTTP_VERIFY_SSL)
print("CA bundle           =", config.HTTP_CA_BUNDLE)
print("Confluence activé   =", config.CONFLUENCE_ENABLED)
print("Problèmes config    =", config.validate_config())
