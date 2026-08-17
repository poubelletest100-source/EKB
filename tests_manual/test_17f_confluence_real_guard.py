from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import main


print("=" * 120)
print("TEST 17f — GARDE CONFLUENCE REELLE")
print("=" * 120)


# =============================================================================
# SAUVEGARDES
# =============================================================================

old_enabled = config.CONFLUENCE_ENABLED

old_validate = config.validate_config
old_ensure = config.ensure_directories
old_load = main._load_step1_result


# =============================================================================
# STUBS UNIQUEMENT POUR LES DEPENDANCES NON CONFLUENCE
#
# IMPORTANT :
# main.confluencer.run n'est PAS mocké.
# On veut appeler la vraie garde runtime.
# =============================================================================

def fake_validate(
    require_excel=True,
):
    return []


def fake_ensure():
    pass


def fake_load():
    return object()


try:

    config.CONFLUENCE_ENABLED = False

    config.validate_config = fake_validate
    config.ensure_directories = fake_ensure
    main._load_step1_result = fake_load


    print()
    print(
        "CONFLUENCE_ENABLED =",
        config.CONFLUENCE_ENABLED,
    )


    print()
    print("=" * 120)
    print("CAS A — from_step=5 / with_confluence=False")
    print("=" * 120)


    result_a = main.run_pipeline(
        from_step=5,
        with_confluence=False,
    )


    print(
        "result :",
        result_a,
    )


    print()
    print("=" * 120)
    print("CAS B — from_step=5 / with_confluence=True")
    print("=" * 120)


    result_b = main.run_pipeline(
        from_step=5,
        with_confluence=True,
    )


    print(
        "result :",
        result_b,
    )


finally:

    config.CONFLUENCE_ENABLED = old_enabled

    config.validate_config = old_validate
    config.ensure_directories = old_ensure
    main._load_step1_result = old_load


print()
print("=" * 120)
print("ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)


print(
    "A — sans Confluence retourne succès vide :",
    result_a is True,
)

print(
    "B — avec Confluence désactivé retourne échec :",
    result_b is False,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)