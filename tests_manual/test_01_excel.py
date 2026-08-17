from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules.rts_download import load_reference_excel

df = load_reference_excel(config.REF_FILE_PATH)

print("Nombre de lignes :", len(df))
print("Colonnes :", df.columns.tolist())
print()
print(df.head(10).to_string(index=False))
print()
print("Types de documents :")
print(df["Type"].value_counts(dropna=False).to_string())
