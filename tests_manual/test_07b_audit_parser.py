from pathlib import Path
import sys
import json
from collections import Counter

from bs4 import BeautifulSoup

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config


REG_ID = "02013R0575-20260626"

base_dir = (
    config.DATA_PATH
    / config.INPUTS_FOLDER
    / REG_ID
)

xml_dir = base_dir / "xml"
json_path = base_dir / "json" / f"{REG_ID}.json"

main_xml = next(
    p for p in xml_dir.glob("*.xml")
    if not p.name.endswith(".doc.xml")
)

wrapper_xml = next(
    p for p in xml_dir.glob("*.doc.xml")
)

print("=" * 80)
print("AUDIT XML PARSER")
print("=" * 80)

print("XML principal :", main_xml.name)
print("Wrapper       :", wrapper_xml.name)
print("JSON          :", json_path.name)

# ------------------------------------------------------------------
# 1. XML principal
# ------------------------------------------------------------------

xml_content = main_xml.read_text(
    encoding="utf-8",
    errors="replace",
)

soup = BeautifulSoup(xml_content, "lxml")

all_articles = soup.find_all("article")

enacting_terms = soup.find("enacting.terms")

articles_in_enacting = (
    enacting_terms.find_all("article")
    if enacting_terms
    else []
)

all_article_ids = [
    article.get("identifier")
    for article in all_articles
]

enacting_article_ids = [
    article.get("identifier")
    for article in articles_in_enacting
]

print()
print("-" * 80)
print("XML")
print("-" * 80)

print("Vraies balises <ARTICLE>                :", len(all_articles))
print("ARTICLE sous <ENACTING.TERMS>           :", len(articles_in_enacting))
print(
    "ARTICLE hors <ENACTING.TERMS>           :",
    len(all_articles) - len(articles_in_enacting),
)

print(
    "Identifiants ARTICLE non vides           :",
    sum(x is not None for x in all_article_ids),
)

xml_id_counter = Counter(
    x for x in enacting_article_ids
    if x
)

xml_duplicates = {
    key: count
    for key, count in xml_id_counter.items()
    if count > 1
}

print("Identifiants ARTICLE uniques            :", len(xml_id_counter))
print("Identifiants ARTICLE dupliqués          :", len(xml_duplicates))

# ------------------------------------------------------------------
# 2. JSON produit
# ------------------------------------------------------------------

data = json.loads(
    json_path.read_text(encoding="utf-8")
)

json_article_ids = [
    str(item.get("metadata", {}).get("Article_number", "")).strip()
    for item in data
]

json_article_ids = [
    x for x in json_article_ids
    if x
]

json_id_counter = Counter(json_article_ids)

json_duplicates = {
    key: count
    for key, count in json_id_counter.items()
    if count > 1
}

print()
print("-" * 80)
print("JSON")
print("-" * 80)

print("Éléments JSON                          :", len(data))
print("Article_number non vides               :", len(json_article_ids))
print("Article_number uniques                 :", len(json_id_counter))
print("Article_number dupliqués               :", len(json_duplicates))

# ------------------------------------------------------------------
# 3. Comparaison XML / JSON
# ------------------------------------------------------------------

xml_ids = set(xml_id_counter)
json_ids = set(json_id_counter)

missing_in_json = sorted(xml_ids - json_ids)
extra_in_json = sorted(json_ids - xml_ids)

print()
print("-" * 80)
print("COMPARAISON")
print("-" * 80)

print("ARTICLE XML absents du JSON            :", len(missing_in_json))
print("Article_number JSON absents du XML     :", len(extra_in_json))

if missing_in_json:
    print()
    print("ARTICLE XML ABSENTS DU JSON :")
    for value in missing_in_json[:100]:
        print(" -", value)

if extra_in_json:
    print()
    print("ARTICLE_NUMBER JSON ABSENTS DU XML :")
    for value in extra_in_json[:100]:
        print(" -", value)

# ------------------------------------------------------------------
# 4. Répartition par fichier source
# ------------------------------------------------------------------

source_counter = Counter(
    item.get("metadata", {}).get("source", "")
    for item in data
)

print()
print("-" * 80)
print("ORIGINE DES ÉLÉMENTS JSON")
print("-" * 80)

for source, count in sorted(source_counter.items()):
    print(f"{source:<50} {count:>6}")

# ------------------------------------------------------------------
# 5. Types de contenu
# ------------------------------------------------------------------

content_type_counter = Counter(
    item.get("metadata", {}).get("content_type", "article")
    for item in data
)

print()
print("-" * 80)
print("TYPES DE CONTENU JSON")
print("-" * 80)

for content_type, count in sorted(content_type_counter.items()):
    print(f"{content_type:<30} {count:>6}")