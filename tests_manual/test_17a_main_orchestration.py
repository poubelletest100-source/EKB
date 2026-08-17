from pathlib import Path
import sys
import inspect


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import main
import config


print("=" * 120)
print("TEST 17a — ORCHESTRATION MAIN.PY")
print("=" * 120)


# =============================================================================
# IDENTITE RUNTIME
# =============================================================================

print()
print("=" * 120)
print("MODULE")
print("=" * 120)

print("main.__file__ :", main.__file__)


# =============================================================================
# CONFIG DEPTH
# =============================================================================

print()
print("=" * 120)
print("CONFIGURATION DEPTH")
print("=" * 120)


for name in [
    "MAX_DEPTH",
    "RTS_DOWNLOAD_DEPTH",
]:

    print(
        name,
        "=",
        getattr(
            config,
            name,
            "<ABSENT>",
        ),
    )


# =============================================================================
# SOURCE DU MAIN
# =============================================================================

print()
print("=" * 120)
print("SOURCE main")
print("=" * 120)


try:

    print(
        inspect.getsource(
            main
        )
    )

except Exception as exc:

    print(
        "Impossible de lire source :",
        repr(exc),
    )


# =============================================================================
# RECHERCHE DES REFERENCES AUX PARAMETRES
# =============================================================================

source = Path(
    main.__file__
).read_text(
    encoding="utf-8",
    errors="replace",
)


print()
print("=" * 120)
print("LIGNES PERTINENTES")
print("=" * 120)


keywords = [
    "from_step",
    "from-step",
    "depth",
    "MAX_DEPTH",
    "RTS_DOWNLOAD_DEPTH",
    "RTS_links",
    "TEXTS_EURLEX",
    "read_excel",
    "rts_download",
    "eli_scraper",
    "xml_parser",
    "chunking",
    "confluencer",
]


for number, line in enumerate(
    source.splitlines(),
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
# FONCTIONS / ATTRIBUTS MAIN
# =============================================================================

print()
print("=" * 120)
print("ATTRIBUTS MAIN")
print("=" * 120)


for name in sorted(
    dir(main)
):

    lower = name.lower()

    if (
        "run" in lower
        or "main" in lower
        or "step" in lower
        or "arg" in lower
        or "depth" in lower
    ):

        print(name)


# =============================================================================
# SOURCES DES FONCTIONS IMPORTANTES
# =============================================================================

for name in [
    "main",
    "run",
    "parse_args",
]:

    obj = getattr(
        main,
        name,
        None,
    )

    print()
    print("=" * 120)
    print(
        "SOURCE :",
        name,
    )
    print("=" * 120)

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


print()
print("=" * 120)
print("FIN")
print("=" * 120)