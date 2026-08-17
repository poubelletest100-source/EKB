from pathlib import Path
import sys
import inspect
import hashlib


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.confluencer as confluencer


print("=" * 120)
print("TEST 15a0 — IDENTITE DU MODULE CONFLUENCER REELLEMENT CHARGE")
print("=" * 120)


print()
print("PROJECT_ROOT :")
print(PROJECT_ROOT)


print()
print("MODULE :")
print(confluencer)


print()
print("confluencer.__file__ :")
print(
    getattr(
        confluencer,
        "__file__",
        None,
    )
)


module_path = Path(
    confluencer.__file__
).resolve()


print()
print("Chemin résolu :")
print(module_path)


print()
print("Existe :")
print(
    module_path.exists()
)


if module_path.exists():

    content = module_path.read_bytes()

    print()
    print("Taille fichier :")
    print(
        len(content)
    )

    print()
    print("SHA256 :")
    print(
        hashlib.sha256(
            content
        ).hexdigest()
    )


print()
print("=" * 120)
print("ATTRIBUTS RECHERCHES")
print("=" * 120)


names = [
    "clean_html_entities",
    "_clean_html_entities",
    "_build_article_body",
    "_group_chunks_by_article",
    "_build_regulation_summary",
    "publish_regulation",
]


for name in names:

    print(
        f"{name:<30}",
        hasattr(
            confluencer,
            name,
        ),
    )


print()
print("=" * 120)
print("NOMS CONTENANT CLEAN / HTML / ENTITY")
print("=" * 120)


for name in sorted(
    dir(
        confluencer
    )
):

    lower = name.lower()

    if (
        "clean" in lower
        or "html" in lower
        or "entit" in lower
    ):

        print(name)


# ============================================================================
# SOURCE REEL DES FONCTIONS
# ============================================================================

for name in [
    "_build_article_body",
    "_group_chunks_by_article",
    "_build_regulation_summary",
]:

    print()
    print("=" * 120)
    print(
        "SOURCE RUNTIME :",
        name,
    )
    print("=" * 120)


    obj = getattr(
        confluencer,
        name,
        None,
    )


    if obj is None:

        print(
            "ABSENT"
        )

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


# ============================================================================
# EXTRAIT PHYSIQUE AUTOUR DE _build_article_body
# ============================================================================

print()
print("=" * 120)
print("EXTRAIT DU FICHIER PHYSIQUE")
print("=" * 120)


if module_path.exists():

    source = module_path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    marker = (
        "def _build_article_body"
    )

    position = source.find(
        marker
    )


    print(
        "Position _build_article_body :",
        position,
    )


    if position >= 0:

        start = max(
            0,
            position - 3000,
        )

        end = min(
            len(source),
            position + 5000,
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