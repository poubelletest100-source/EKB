from pathlib import Path
import sys
import inspect
import hashlib


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config


print("=" * 120)
print("TEST 17c — PRECONDITIONS CONFIGURATION / REPRISE")
print("=" * 120)


# =============================================================================
# MODULE RUNTIME
# =============================================================================

module_path = Path(
    config.__file__
).resolve()


print()
print("=" * 120)
print("MODULE")
print("=" * 120)

print(
    "config.__file__ :",
    module_path,
)

print(
    "Existe :",
    module_path.exists(),
)


if module_path.exists():

    content = module_path.read_bytes()

    print(
        "Taille :",
        len(content),
    )

    print(
        "SHA256 :",
        hashlib.sha256(
            content
        ).hexdigest(),
    )


# =============================================================================
# VALEURS DE CONFIG IMPORTANTES
# =============================================================================

print()
print("=" * 120)
print("VALEURS RUNTIME")
print("=" * 120)


names = [
    "REF_FILE_PATH",
    "RTS_LINKS_FILE",
    "DATA_PATH",
    "INPUTS_FOLDER",
    "MAX_DEPTH",
    "RTS_DOWNLOAD_DEPTH",
    "CONFLUENCE_ENABLED",
    "CONFLUENCE_BASE_URL",
    "CONFLUENCE_SPACE_KEY",
    "CONFLUENCE_ROOT_TITLE",
]


for name in names:

    print(
        f"{name:<30}",
        "=",
        repr(
            getattr(
                config,
                name,
                "<ABSENT>",
            )
        ),
    )


# =============================================================================
# EXISTENCE DES CHEMINS
# =============================================================================

print()
print("=" * 120)
print("EXISTENCE DES ARTEFACTS")
print("=" * 120)


for name in [
    "REF_FILE_PATH",
    "RTS_LINKS_FILE",
]:

    value = getattr(
        config,
        name,
        None,
    )

    print()
    print(
        name,
        ":",
        value,
    )


    if value is not None:

        path = Path(
            value
        )

        print(
            "exists :",
            path.exists(),
        )

        print(
            "is_file :",
            path.is_file(),
        )


# =============================================================================
# SOURCE validate_config
# =============================================================================

print()
print("=" * 120)
print("SOURCE validate_config")
print("=" * 120)


validate = getattr(
    config,
    "validate_config",
    None,
)


if validate is None:

    print("ABSENT")

else:

    try:

        print(
            inspect.getsource(
                validate
            )
        )

    except Exception as exc:

        print(
            "Impossible :",
            repr(exc),
        )


# =============================================================================
# APPELS SUR CONFIG REELLE
# =============================================================================

print()
print("=" * 120)
print("VALIDATION CONFIG REELLE")
print("=" * 120)


for require_excel in [
    True,
    False,
]:

    try:

        result = config.validate_config(
            require_excel=require_excel,
        )

        print()
        print(
            "require_excel =",
            require_excel,
        )

        print(
            "problems =",
            result,
        )

    except Exception as exc:

        print()
        print(
            "require_excel =",
            require_excel,
        )

        print(
            "ERROR :",
            repr(exc),
        )


# =============================================================================
# LIGNES PERTINENTES DU FICHIER
# =============================================================================

print()
print("=" * 120)
print("LIGNES PERTINENTES")
print("=" * 120)


if module_path.exists():

    source = module_path.read_text(
        encoding="utf-8",
        errors="replace",
    )


    keywords = [
        "validate_config",
        "REF_FILE_PATH",
        "RTS_LINKS_FILE",
        "CONFLUENCE",
        "require_excel",
        "MAX_DEPTH",
        "RTS_DOWNLOAD_DEPTH",
        "INPUTS_FOLDER",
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


print()
print("=" * 120)
print("FIN")
print("=" * 120)