from pathlib import Path
import sys
import inspect
import hashlib


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import main
import modules.confluencer as confluencer


print("=" * 120)
print("TEST 17e — CONTRAT ACTIVATION CONFLUENCE")
print("=" * 120)


# =============================================================================
# IDENTITE RUNTIME
# =============================================================================

module_path = Path(
    confluencer.__file__
).resolve()


print()
print("=" * 120)
print("MODULE CONFLUENCER")
print("=" * 120)

print(
    "Fichier :",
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
# CONFIGURATION REELLE
# =============================================================================

print()
print("=" * 120)
print("CONFIGURATION CONFLUENCE")
print("=" * 120)


for name in [
    "CONFLUENCE_ENABLED",
    "CONFLUENCE_URL",
    "CONFLUENCE_SPACE_KEY",
    "CONFLUENCE_ROOT_TITLE",
    "CONFLUENCE_USER",
    "CONFLUENCE_PASSWORD",
]:

    value = getattr(
        config,
        name,
        "<ABSENT>",
    )

    if name == "CONFLUENCE_PASSWORD" and value:
        value = "<SET>"

    print(
        name,
        "=",
        repr(value),
    )


# =============================================================================
# SOURCE confluencer.run
# =============================================================================

print()
print("=" * 120)
print("SOURCE confluencer.run")
print("=" * 120)


run_func = getattr(
    confluencer,
    "run",
    None,
)


if run_func is None:

    print("ABSENT")

else:

    try:

        print(
            inspect.getsource(
                run_func
            )
        )

    except Exception as exc:

        print(
            "Impossible :",
            repr(exc),
        )


# =============================================================================
# SOURCE DES FONCTIONS DE CONNEXION POSSIBLES
# =============================================================================

for name in sorted(
    dir(confluencer)
):

    lower = name.lower()

    if (
        "client" in lower
        or "confluence" in lower
        or "connect" in lower
        or "enabled" in lower
        or "run" == lower
    ):

        obj = getattr(
            confluencer,
            name,
        )

        if callable(obj):

            print()
            print("=" * 120)
            print(
                "SOURCE :",
                name,
            )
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
# VALIDATION CONFIG SELON ENABLED
# =============================================================================

print()
print("=" * 120)
print("validate_config / CONFLUENCE_ENABLED")
print("=" * 120)


old_enabled = config.CONFLUENCE_ENABLED


try:

    for enabled in [
        False,
        True,
    ]:

        config.CONFLUENCE_ENABLED = (
            enabled
        )

        problems = (
            config.validate_config(
                require_excel=False
            )
        )

        print()
        print(
            "CONFLUENCE_ENABLED =",
            enabled,
        )

        print(
            "problems =",
            problems,
        )


finally:

    config.CONFLUENCE_ENABLED = (
        old_enabled
    )


# =============================================================================
# TEST MAIN — AUCUN RESEAU
#
# On remplace confluencer.run pour voir si main l'appelle
# indépendamment de CONFLUENCE_ENABLED.
# =============================================================================

print()
print("=" * 120)
print("MAIN / with_confluence")
print("=" * 120)


old_validate = config.validate_config
old_ensure = config.ensure_directories

old_load = main._load_step1_result
old_conf_run = main.confluencer.run


def fake_validate(
    require_excel=True,
):

    return []


def fake_ensure():

    pass


def fake_load():

    return object()


for enabled in [
    False,
    True,
]:

    for with_confluence in [
        False,
        True,
    ]:

        calls = []


        def fake_confluence():

            calls.append(
                "confluence_run"
            )

            return {}


        try:

            config.CONFLUENCE_ENABLED = (
                enabled
            )

            config.validate_config = (
                fake_validate
            )

            config.ensure_directories = (
                fake_ensure
            )

            main._load_step1_result = (
                fake_load
            )

            main.confluencer.run = (
                fake_confluence
            )


            result = main.run_pipeline(
                from_step=5,
                with_confluence=with_confluence,
            )


            print()
            print(
                "CONFLUENCE_ENABLED =",
                enabled,
                "| with_confluence =",
                with_confluence,
            )

            print(
                "result =",
                result,
            )

            print(
                "calls =",
                calls,
            )


        finally:

            config.CONFLUENCE_ENABLED = (
                old_enabled
            )

            config.validate_config = (
                old_validate
            )

            config.ensure_directories = (
                old_ensure
            )

            main._load_step1_result = (
                old_load
            )

            main.confluencer.run = (
                old_conf_run
            )


print()
print("=" * 120)
print("FIN")
print("=" * 120)