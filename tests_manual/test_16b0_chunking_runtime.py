from pathlib import Path
import sys
import inspect
import hashlib


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.chunking as chunking


print("=" * 120)
print("TEST 16b0 — IDENTITE DU MODULE CHUNKING RUNTIME")
print("=" * 120)


module_path = Path(
    chunking.__file__
).resolve()


print()
print("MODULE :")
print(chunking)

print()
print("chunking.__file__ :")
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
# ATTRIBUTS IMPORTANTS
# =============================================================================

names = [
    "_CELEX_REGEX",
    "extract_external_references",
    "collect_all_references",
    "_known_regulation_ids",
    "_tuple_to_reg_id",
    "_tuple_to_celex",
    "run_recursive_references",
    "run",
]


print()
print("=" * 120)
print("ATTRIBUTS")
print("=" * 120)


for name in names:

    print(
        f"{name:<35}",
        hasattr(
            chunking,
            name,
        ),
    )


# =============================================================================
# NOMS RELATIFS A CELEX / IDENTITE / RECURSION
# =============================================================================

print()
print("=" * 120)
print("NOMS RUNTIME PERTINENTS")
print("=" * 120)


for name in sorted(
    dir(chunking)
):

    lower = name.lower()

    if (
        "celex" in lower
        or "tuple" in lower
        or "known" in lower
        or "refer" in lower
        or "recurs" in lower
    ):

        print(name)


# =============================================================================
# VALEUR REGEX
# =============================================================================

print()
print("=" * 120)
print("_CELEX_REGEX")
print("=" * 120)


regex = getattr(
    chunking,
    "_CELEX_REGEX",
    None,
)


print(
    regex
)


if regex is not None:

    print(
        "pattern :",
        getattr(
            regex,
            "pattern",
            None,
        ),
    )


# =============================================================================
# SOURCES RUNTIME
# =============================================================================

functions = [
    "extract_external_references",
    "collect_all_references",
    "_known_regulation_ids",
    "_tuple_to_celex",
    "_tuple_to_reg_id",
    "run_recursive_references",
    "run",
]


for name in functions:

    print()
    print("=" * 120)
    print(
        "SOURCE RUNTIME :",
        name,
    )
    print("=" * 120)


    obj = getattr(
        chunking,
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
            "Impossible de lire le source :",
            repr(exc),
        )


# =============================================================================
# TEST DE CONVERSION SI _tuple_to_celex EXISTE
# =============================================================================

converter = getattr(
    chunking,
    "_tuple_to_celex",
    None,
)


if converter is not None:

    print()
    print("=" * 120)
    print("TEST _tuple_to_celex")
    print("=" * 120)


    samples = [
        ("reg", 2013, 575),
        ("dir", 2013, 36),
        ("reg", 2010, 1093),
        ("reg", 2012, 648),
        ("dir", 2014, 59),
    ]


    for item in samples:

        try:

            result = converter(
                item
            )

            print(
                item,
                "->",
                result,
            )

        except Exception as exc:

            print(
                item,
                "-> ERROR",
                repr(exc),
            )


# =============================================================================
# EXTRAIT PHYSIQUE AUTOUR DE run_recursive_references
# =============================================================================

print()
print("=" * 120)
print("EXTRAIT PHYSIQUE AUTOUR DE run_recursive_references")
print("=" * 120)


if module_path.exists():

    source = module_path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    marker = "def run_recursive_references"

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
            position - 4000,
        )

        end = min(
            len(source),
            position + 9000,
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