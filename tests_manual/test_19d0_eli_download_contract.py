from pathlib import Path
import sys
import inspect


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19d0 — CONTRAT DES TELECHARGEMENTS INTERNES ELI")
print("=" * 120)


module_path = Path(
    eli_scraper.__file__
).resolve()


source = module_path.read_text(
    encoding="utf-8",
    errors="replace",
)


# =============================================================================
# FONCTIONS SUSCEPTIBLES DE GERER LES MANIFESTATIONS / DOWNLOADS
# =============================================================================

keywords = (
    "download",
    "manifest",
    "fallback",
    "format",
    "zip",
)


candidates = []


for name in sorted(dir(eli_scraper)):

    if not any(
        keyword in name.lower()
        for keyword in keywords
    ):
        continue

    obj = getattr(
        eli_scraper,
        name,
    )

    if callable(obj):

        candidates.append(
            name
        )


print()
print("=" * 120)
print("FONCTIONS CANDIDATES")
print("=" * 120)

for name in candidates:
    print(name)


# =============================================================================
# SOURCE
# =============================================================================

for name in candidates:

    obj = getattr(
        eli_scraper,
        name,
    )

    print()
    print("=" * 120)
    print("SOURCE :", name)
    print("=" * 120)

    try:

        print(
            inspect.getsource(
                obj
            )
        )

    except Exception as exc:

        print(
            "Impossible :",
            repr(exc),
        )


# =============================================================================
# SIGNATURES
# =============================================================================

print()
print("=" * 120)
print("SIGNATURES")
print("=" * 120)


for name in candidates:

    obj = getattr(
        eli_scraper,
        name,
    )

    try:

        print(
            name,
            inspect.signature(
                obj
            ),
        )

    except Exception as exc:

        print(
            name,
            "ERROR",
            repr(exc),
        )


# =============================================================================
# LIGNES RETOUR / ERREURS / ECRITURES
# =============================================================================

print()
print("=" * 120)
print("LIGNES IMPORTANTES")
print("=" * 120)


line_keywords = [
    "return",
    "except",
    "raise",
    "unlink",
    "write_",
    "mkdir",
    "status_code",
    "raise_for_status",
    "Not Found",
    "None",
]


for number, line in enumerate(
    source.splitlines(),
    start=1,
):

    if any(
        keyword.lower() in line.lower()
        for keyword in line_keywords
    ):

        print(
            f"{number:>5}:",
            line,
        )


print()
print("=" * 120)
print("FIN")
print("=" * 120)