from pathlib import Path
import sys
import inspect

from bs4 import BeautifulSoup


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19s — ORDRE ET DEDUPLICATION DE _legal_resources")
print("=" * 120)


# =============================================================================
# INTROSPECTION
# =============================================================================

print()
print("=" * 120)
print("SOURCE RUNTIME")
print("=" * 120)

try:
    print(
        inspect.getsource(
            eli_scraper._legal_resources
        )
    )
except Exception as exc:
    print(
        "Source indisponible :",
        repr(exc),
    )


# =============================================================================
# RESOURCES SYNTHETIQUES
# =============================================================================

R1 = "https://example.test/resource/OLD"
R2 = "https://example.test/resource/MIDDLE"
R3 = "https://example.test/resource/NEW"


def extract(html):

    soup = BeautifulSoup(
        html,
        "lxml",
    )

    return eli_scraper._legal_resources(
        soup
    )


# =============================================================================
# A — ORDRE NORMAL
# =============================================================================

html_a = f"""
<html>
<head>
<meta typeof="eli:LegalResource" about="{R1}" />
<meta typeof="eli:LegalResource" about="{R2}" />
<meta typeof="eli:LegalResource" about="{R3}" />
</head>
</html>
"""

a = extract(
    html_a
)


# =============================================================================
# B — ORDRE INVERSE
# =============================================================================

html_b = f"""
<html>
<head>
<meta typeof="eli:LegalResource" about="{R3}" />
<meta typeof="eli:LegalResource" about="{R2}" />
<meta typeof="eli:LegalResource" about="{R1}" />
</head>
</html>
"""

b = extract(
    html_b
)


# =============================================================================
# C — DUPLICATS
# =============================================================================

html_c = f"""
<html>
<head>
<meta typeof="eli:LegalResource" about="{R1}" />
<meta typeof="eli:LegalResource" about="{R2}" />
<meta typeof="eli:LegalResource" about="{R1}" />
<meta typeof="eli:LegalResource" about="{R3}" />
<meta typeof="eli:LegalResource" about="{R2}" />
</head>
</html>
"""

c = extract(
    html_c
)


# =============================================================================
# D — META SANS ABOUT
# =============================================================================

html_d = f"""
<html>
<head>
<meta typeof="eli:LegalResource" />
<meta typeof="eli:LegalResource" about="{R2}" />
</head>
</html>
"""

d = extract(
    html_d
)


# =============================================================================
# E — MIX DIFFERENTS TYPES RDFa
# =============================================================================

html_e = f"""
<html>
<head>
<link typeof="eli:LegalResource" about="{R1}" />
<meta typeof="eli:LegalResource" about="{R2}" />
<div typeof="eli:LegalResource" about="{R3}"></div>
</head>
</html>
"""

e = extract(
    html_e
)


# =============================================================================
# AFFICHAGE
# =============================================================================

def show(
    name,
    value,
):

    print()
    print("=" * 120)
    print(name)
    print("=" * 120)

    print(
        "Résultat :",
        value,
    )

    print(
        "Nombre :",
        len(value),
    )

    if value:
        print(
            "Dernière resource :",
            value[-1],
        )


show(
    "A — ORDRE R1 R2 R3",
    a,
)

show(
    "B — ORDRE R3 R2 R1",
    b,
)

show(
    "C — DUPLICATS",
    c,
)

show(
    "D — ABOUT ABSENT",
    d,
)

show(
    "E — TYPES DE TAG DIFFERENTS",
    e,
)


# =============================================================================
# ASSERTIONS DIAGNOSTIQUES
# =============================================================================

print()
print("=" * 120)
print("ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)


print(
    "Ordre HTML conservé dans A :",
    a == [R1, R2, R3],
)


print(
    "Inverser HTML inverse le résultat :",
    b == [R3, R2, R1],
)


print(
    "resources[-1] dépend de l'ordre HTML :",
    (
        len(a) > 0
        and len(b) > 0
        and a[-1] != b[-1]
    ),
)


print(
    "Duplicats supprimés :",
    len(c) == len(set(c)),
)


print(
    "Ordre après déduplication :",
    c,
)


print(
    "Meta sans about ignorée :",
    (
        None not in d
        and "" not in d
    ),
)


print(
    "Seuls certains tags sont reconnus :",
    e,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)