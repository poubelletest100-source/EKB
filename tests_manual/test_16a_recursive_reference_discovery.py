from pathlib import Path
import sys
import json
import re
from collections import Counter, defaultdict


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.chunking as chunking


REG_ID = "02013R0575-20260626"

json_path = (
    Path(config.DATA_PATH)
    / config.INPUTS_FOLDER
    / REG_ID
    / "json"
    / f"{REG_ID}.json"
)


data = json.loads(
    json_path.read_text(
        encoding="utf-8"
    )
)


# =============================================================================
# OUTILS
# =============================================================================

def canonical_article(value):

    value = str(value or "").strip()

    if not value:
        return None

    if value.upper().startswith("PREAMBLE:"):
        return None

    m = re.fullmatch(
        r"0*(\d+)([A-Za-z]*)",
        value,
    )

    if not m:
        return value

    return (
        str(int(m.group(1)))
        + m.group(2).upper()
    )


def celex_from_runtime_tuple(value):

    doc_type, year, number = value

    letter = {
        "reg": "R",
        "dir": "L",
    }.get(
        str(doc_type).lower()
    )

    if not letter:
        return str(value)

    return (
        f"3{int(year):04d}"
        f"{letter}"
        f"{int(number):04d}"
    )


# =============================================================================
# TEXTES
# =============================================================================

article_texts = []


for doc in data:

    article = canonical_article(
        doc.get(
            "metadata",
            {}
        ).get(
            "Article_number"
        )
    )

    if not article:
        continue

    article_texts.append(
        (
            article,
            doc.get(
                "text",
                ""
            ),
        )
    )


all_text = "\n".join(
    text
    for _, text
    in article_texts
)


print("=" * 120)
print("TEST 16a — RECURSION CELEX : COUVERTURE REELLE")
print("=" * 120)

print(
    "Articles analysés :",
    len(article_texts),
)

print(
    "Caractères texte :",
    len(all_text),
)


# =============================================================================
# 1. VRAIE EXTRACTION DU CODE EKB_rpc
# =============================================================================

runtime_refs = (
    chunking.extract_external_references(
        str(json_path)
    )
)


runtime_celex = {
    celex_from_runtime_tuple(ref)
    for ref in runtime_refs
}


print()
print("=" * 120)
print("EXTRACTION BASELINE EKB_rpc")
print("=" * 120)

print(
    "Références retournées :",
    len(runtime_refs),
)


for ref in sorted(runtime_celex):

    print(ref)


# =============================================================================
# 2. CELEX EXPLICITES DANS LE TEXTE
#
# Diagnostic plus large :
# tous types de secteur 3, pas seulement R/L.
# =============================================================================

explicit_pattern = re.compile(
    r"(?<![A-Z0-9])"
    r"(3\d{4}[A-Z]\d{4})"
    r"(?![A-Z0-9])",
    re.IGNORECASE,
)


explicit_all = {
    value.upper()
    for value in explicit_pattern.findall(
        all_text
    )
}


explicit_by_type = Counter(
    value[5]
    for value in explicit_all
)


print()
print("=" * 120)
print("CELEX EXPLICITES PRESENTS DANS LE TEXTE")
print("=" * 120)

print(
    "CELEX explicites uniques tous types :",
    len(explicit_all),
)

print(
    "Répartition par lettre :",
    dict(
        sorted(
            explicit_by_type.items()
        )
    ),
)


for value in sorted(explicit_all)[:100]:

    print(value)


# =============================================================================
# 3. REFERENCES JURIDIQUES NATURELLES
#
# Exemples :
# Regulation (EU) 2019/876
# Regulation (EU) No 575/2013
# Directive 2013/36/EU
# Decision (EU) 2021/1753
# =============================================================================

natural_targets = defaultdict(
    list
)


# -----------------------------------------------------------------------------
# Regulation (...) No NUMBER/YEAR
# Exemple : Regulation (EU) No 575/2013
# -----------------------------------------------------------------------------

pattern_reg_no = re.compile(
    r"\bRegulation\s*"
    r"\([^)]{1,30}\)\s*"
    r"No\s+"
    r"(\d{1,4})/(\d{4})",
    re.IGNORECASE,
)


for match in pattern_reg_no.finditer(
    all_text
):

    number = int(
        match.group(1)
    )

    year = int(
        match.group(2)
    )

    celex = (
        f"3{year:04d}"
        f"R"
        f"{number:04d}"
    )

    natural_targets[
        celex
    ].append(
        match.group(0)
    )


# -----------------------------------------------------------------------------
# Regulation (...) YEAR/NUMBER
# Exemple : Regulation (EU) 2019/876
# -----------------------------------------------------------------------------

pattern_reg_new = re.compile(
    r"\bRegulation\s*"
    r"\([^)]{1,30}\)\s*"
    r"(?!No\b)"
    r"(\d{4})/(\d{1,4})",
    re.IGNORECASE,
)


for match in pattern_reg_new.finditer(
    all_text
):

    year = int(
        match.group(1)
    )

    number = int(
        match.group(2)
    )

    celex = (
        f"3{year:04d}"
        f"R"
        f"{number:04d}"
    )

    natural_targets[
        celex
    ].append(
        match.group(0)
    )


# -----------------------------------------------------------------------------
# Directive YEAR/NUMBER/EU|EC|EEC
# -----------------------------------------------------------------------------

pattern_directive = re.compile(
    r"\bDirective\s+"
    r"(\d{4})/(\d{1,4})/"
    r"(?:EU|EC|EEC)",
    re.IGNORECASE,
)


for match in pattern_directive.finditer(
    all_text
):

    year = int(
        match.group(1)
    )

    number = int(
        match.group(2)
    )

    celex = (
        f"3{year:04d}"
        f"L"
        f"{number:04d}"
    )

    natural_targets[
        celex
    ].append(
        match.group(0)
    )


# -----------------------------------------------------------------------------
# Decision (EU) YEAR/NUMBER
# -----------------------------------------------------------------------------

pattern_decision = re.compile(
    r"\bDecision\s*"
    r"\([^)]{1,30}\)\s*"
    r"(\d{4})/(\d{1,4})",
    re.IGNORECASE,
)


for match in pattern_decision.finditer(
    all_text
):

    year = int(
        match.group(1)
    )

    number = int(
        match.group(2)
    )

    celex = (
        f"3{year:04d}"
        f"D"
        f"{number:04d}"
    )

    natural_targets[
        celex
    ].append(
        match.group(0)
    )


natural_celex = set(
    natural_targets
)


print()
print("=" * 120)
print("REFERENCES JURIDIQUES NATURELLES")
print("=" * 120)

print(
    "Cibles CELEX naturelles uniques reconstruites :",
    len(natural_celex),
)

print(
    "Occurrences naturelles totales :",
    sum(
        len(values)
        for values
        in natural_targets.values()
    ),
)


natural_by_type = Counter(
    value[5]
    for value in natural_celex
)


print(
    "Répartition cibles par type :",
    dict(
        sorted(
            natural_by_type.items()
        )
    ),
)


# =============================================================================
# 4. COMPARAISON
# =============================================================================

natural_detected_runtime = (
    natural_celex
    & runtime_celex
)

natural_missed_runtime = (
    natural_celex
    - runtime_celex
)


print()
print("=" * 120)
print("COMPARAISON BASELINE / REFERENCES NATURELLES")
print("=" * 120)

print(
    "Cibles naturelles :",
    len(natural_celex),
)

print(
    "Cibles naturelles détectées "
    "par extract_external_references :",
    len(
        natural_detected_runtime
    ),
)

print(
    "Cibles naturelles NON détectées "
    "par extract_external_references :",
    len(
        natural_missed_runtime
    ),
)


if natural_celex:

    print(
        "Taux de couverture cibles naturelles :",
        round(
            100
            * len(
                natural_detected_runtime
            )
            / len(
                natural_celex
            ),
            4,
        ),
        "%",
    )


# =============================================================================
# 5. TOP REFERENCES NATURELLES
# =============================================================================

ranking = sorted(
    natural_targets.items(),
    key=lambda item: len(
        item[1]
    ),
    reverse=True,
)


print()
print("=" * 120)
print("TOP REFERENCES NATURELLES")
print("=" * 120)


for celex, occurrences in ranking[:50]:

    print()
    print(
        celex,
        "->",
        len(occurrences),
        "occurrence(s)",
    )

    print(
        "Exemple :",
        repr(
            occurrences[0]
        ),
    )

    print(
        "Détecté baseline :",
        celex
        in runtime_celex,
    )


# =============================================================================
# 6. PROVENANCE ARTICLE DES REFERENCES NATURELLES
# =============================================================================

article_refs = defaultdict(
    set
)


all_natural_patterns = [
    (
        "R_NO",
        pattern_reg_no,
    ),
    (
        "R_NEW",
        pattern_reg_new,
    ),
    (
        "L",
        pattern_directive,
    ),
    (
        "D",
        pattern_decision,
    ),
]


for article, text in article_texts:

    for kind, pattern in all_natural_patterns:

        for match in pattern.finditer(
            text
        ):

            if kind == "R_NO":

                number = int(
                    match.group(1)
                )

                year = int(
                    match.group(2)
                )

                celex = (
                    f"3{year:04d}"
                    f"R"
                    f"{number:04d}"
                )

            elif kind == "R_NEW":

                year = int(
                    match.group(1)
                )

                number = int(
                    match.group(2)
                )

                celex = (
                    f"3{year:04d}"
                    f"R"
                    f"{number:04d}"
                )

            elif kind == "L":

                year = int(
                    match.group(1)
                )

                number = int(
                    match.group(2)
                )

                celex = (
                    f"3{year:04d}"
                    f"L"
                    f"{number:04d}"
                )

            else:

                year = int(
                    match.group(1)
                )

                number = int(
                    match.group(2)
                )

                celex = (
                    f"3{year:04d}"
                    f"D"
                    f"{number:04d}"
                )


            article_refs[
                article
            ].add(
                celex
            )


articles_with_natural_refs = {
    article: refs
    for article, refs
    in article_refs.items()
    if refs
}


print()
print("=" * 120)
print("PROVENANCE ARTICLE")
print("=" * 120)

print(
    "Articles contenant au moins "
    "une référence juridique naturelle :",
    len(
        articles_with_natural_refs
    ),
)


ranking_articles = sorted(
    articles_with_natural_refs.items(),
    key=lambda item: len(
        item[1]
    ),
    reverse=True,
)


for article, refs in ranking_articles[:30]:

    print(
        "Article",
        article,
        "->",
        len(refs),
        "cible(s) :",
        sorted(refs)[:20],
    )


# =============================================================================
# 7. TYPES NON SUPPORTES
# =============================================================================

unsupported_explicit = {
    value
    for value in explicit_all
    if value[5] not in {
        "R",
        "L",
    }
}


unsupported_natural = {
    value
    for value in natural_celex
    if value[5] not in {
        "R",
        "L",
    }
}


print()
print("=" * 120)
print("TYPES NON SUPPORTES PAR LA BASELINE")
print("=" * 120)

print(
    "CELEX explicites non R/L :",
    len(
        unsupported_explicit
    ),
)

print(
    sorted(
        unsupported_explicit
    )
)

print(
    "Cibles naturelles non R/L :",
    len(
        unsupported_natural
    ),
)

print(
    sorted(
        unsupported_natural
    )[:100]
)


# =============================================================================
# RESUME
# =============================================================================

print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "Références baseline :",
    len(
        runtime_refs
    ),
)

print(
    "CELEX explicites texte :",
    len(
        explicit_all
    ),
)

print(
    "Cibles naturelles reconstruites :",
    len(
        natural_celex
    ),
)

print(
    "Cibles naturelles détectées baseline :",
    len(
        natural_detected_runtime
    ),
)

print(
    "Cibles naturelles manquées baseline :",
    len(
        natural_missed_runtime
    ),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)