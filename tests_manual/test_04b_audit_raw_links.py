from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules.rts_download import (
    load_reference_excel,
    _extract_all_links_from_pdf,
    _extract_celex_from_url,
    extract_links,
)

df = load_reference_excel(config.REF_FILE_PATH)

filename = df.iloc[0]["filename"]
pdf_dir = config.DATA_PATH / config.RTS_PDF_FOLDER
pdf_path = pdf_dir / filename

if not pdf_path.is_file():
    raise FileNotFoundError(pdf_path)

# ------------------------------------------------------------
# 1. Toutes les annotations URI présentes dans le PDF
# ------------------------------------------------------------

raw_links = _extract_all_links_from_pdf(
    filename,
    pdf_dir,
)

raw_links = sorted(raw_links)

# ------------------------------------------------------------
# 2. Classification
# ------------------------------------------------------------

with_celex = []
without_celex = []

eurlex_with_celex = []
eurlex_without_celex = []
other_links = []

for url in raw_links:

    celex = _extract_celex_from_url(url)

    if celex:
        with_celex.append((url, celex))
    else:
        without_celex.append(url)

    if "eur-lex.europa.eu" in url.lower():
        if celex:
            eurlex_with_celex.append((url, celex))
        else:
            eurlex_without_celex.append(url)
    else:
        other_links.append(url)

# ------------------------------------------------------------
# 3. Résultat actuel de extract_links()
# ------------------------------------------------------------

parsed = extract_links(
    filename,
    pdf_dir,
)

parsed_celex = set(
    parsed["Related_to_CELEX"]
    .dropna()
    .astype(str)
)

raw_celex = set(
    celex
    for _, celex in with_celex
)

# ------------------------------------------------------------
# 4. Statistiques
# ------------------------------------------------------------

print("=" * 70)
print("AUDIT DES LIENS PDF")
print("=" * 70)

print("PDF :", pdf_path)
print()

print("Annotations URI uniques       :", len(raw_links))
print("Liens contenant un CELEX      :", len(with_celex))
print("CELEX uniques détectés        :", len(raw_celex))
print("Lignes retournées extract_links:", len(parsed))
print()

print("EUR-Lex + CELEX               :", len(eurlex_with_celex))
print("EUR-Lex sans CELEX            :", len(eurlex_without_celex))
print("Liens hors EUR-Lex            :", len(other_links))
print()

# ------------------------------------------------------------
# 5. Comparaison exhaustive
# ------------------------------------------------------------

missing = raw_celex - parsed_celex
extra = parsed_celex - raw_celex

print("CELEX bruts non retournés     :", len(missing))
print("CELEX retournés non détectés  :", len(extra))

if missing:
    print("\nCELEX MANQUANTS :")
    for celex in sorted(missing):
        print(" -", celex)

if extra:
    print("\nCELEX SUPPLÉMENTAIRES :")
    for celex in sorted(extra):
        print(" -", celex)

# ------------------------------------------------------------
# 6. Liens EUR-Lex non interprétés
# ------------------------------------------------------------

if eurlex_without_celex:
    print("\n" + "=" * 70)
    print("LIENS EUR-LEX SANS CELEX")
    print("=" * 70)

    for url in eurlex_without_celex:
        print(url)

# ------------------------------------------------------------
# 7. Liens externes
# ------------------------------------------------------------

if other_links:
    print("\n" + "=" * 70)
    print("LIENS HORS EUR-LEX")
    print("=" * 70)

    for url in other_links:
        print(url)