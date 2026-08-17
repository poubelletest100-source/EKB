from pathlib import Path
import sys
import inspect
import hashlib


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 16c — CONTRAT RUNTIME ELI SCRAPER / RECURSION")
print("=" * 120)


module_path = Path(
    eli_scraper.__file__
).resolve()


print()
print("MODULE :")
print(eli_scraper)

print()
print("FICHIER :")
print(module_path)

print()
print("Existe :")
print(module_path.exists())


if module_path.exists():

    content = module_path.read_bytes()

    print()
    print("Taille :")
    print(len(content))

    print()
    print("SHA256 :")
    print(
        hashlib.sha256(
            content
        ).hexdigest()
    )


# =============================================================================
# ATTRIBUTS
# =============================================================================

print()
print("=" * 120)
print("ATTRIBUTS PERTINENTS")
print("=" * 120)


for name in sorted(
    dir(eli_scraper)
):

    lower = name.lower()

    if (
        "scrape" in lower
        or "tuple" in lower
        or "celex" in lower
        or "reg" in lower
        or "consol" in lower
        or "folder" in lower
        or "output" in lower
        or "eli" in lower
    ):

        print(name)


# =============================================================================
# FONCTIONS IMPORTANTES
# =============================================================================

candidate_names = [
    "scrape_from_tuple",
    "scrape",
    "_tuple_to_celex",
    "_tuple_to_reg_id",
    "_celex_to_reg_id",
    "_get_consolidated",
    "_resolve_consolidated",
]


for name in candidate_names:

    print()
    print("=" * 120)
    print(
        "SOURCE :",
        name,
    )
    print("=" * 120)


    obj = getattr(
        eli_scraper,
        name,
        None,
    )


    if obj is None:

        print("ABSENT")
        continue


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
# SOURCE COMPLET — LIGNES CONTENANT mkdir / output / CELEX / consolidated
# =============================================================================

print()
print("=" * 120)
print("LIGNES DE CODE LIEES AUX NOMS DE DOSSIERS")
print("=" * 120)


if module_path.exists():

    source = module_path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    lines = source.splitlines()


    keywords = (
        "mkdir",
        "output_path",
        "reg_id",
        "celex",
        "consolid",
        "folder",
        "directory",
        "eli/",
    )


    for number, line in enumerate(
        lines,
        start=1,
    ):

        lower = line.lower()

        if any(
            keyword.lower() in lower
            for keyword in keywords
        ):

            print(
                f"{number:>5}:",
                line,
            )


# =============================================================================
# EXTRAIT AUTOUR DE scrape_from_tuple
# =============================================================================

print()
print("=" * 120)
print("EXTRAIT AUTOUR DE scrape_from_tuple")
print("=" * 120)


if module_path.exists():

    marker = "def scrape_from_tuple"

    position = source.find(
        marker
    )

    print(
        "Position :",
        position,
    )


    if position >= 0:

        start = max(
            0,
            position - 5000,
        )

        end = min(
            len(source),
            position + 12000,
        )

        print()
        print(
            source[
                start:end
            ]
        )


print()
print("=" * 120)
print("FIN")
print("=" * 120)