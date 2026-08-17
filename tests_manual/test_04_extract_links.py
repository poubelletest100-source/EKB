from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules.rts_download import load_reference_excel, extract_links

df = load_reference_excel(config.REF_FILE_PATH)
filename = df.iloc[0]["filename"]
pdf_dir = config.DATA_PATH / config.RTS_PDF_FOLDER
pdf_path = pdf_dir / filename

if not pdf_path.is_file():
    raise FileNotFoundError(
        f"{pdf_path} n'existe pas. Exécuter d'abord test_03_one_pdf.py"
    )

links = extract_links(filename, pdf_dir)
print(links.to_string(index=False))
print()
print("Nombre de lignes :", len(links))
