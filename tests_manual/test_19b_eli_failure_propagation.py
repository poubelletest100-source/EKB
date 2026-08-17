from pathlib import Path
import sys

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import main
import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19b — PROPAGATION DES ECHECS STAGE2")
print("=" * 120)


# =============================================================================
# DATAFRAME MINIMAL
# =============================================================================

df_links = pd.DataFrame(
    [
        {
            "Type": "Directive",
            "Year": 2013,
            "Number": 36,
        },
        {
            "Type": "Regulation",
            "Year": 2013,
            "Number": 575,
        },
        {
            "Type": "Regulation",
            "Year": 2022,
            "Number": 2554,
        },
    ]
)


# =============================================================================
# PARTIE A — CONTRAT DIRECT eli_scraper.run()
# =============================================================================

print()
print("=" * 120)
print("PARTIE A — eli_scraper.run")
print("=" * 120)


old_scrape_parallel = eli_scraper.scrape_documents_parallel
old_ensure = config.ensure_directories


def fake_ensure():
    pass


config.ensure_directories = fake_ensure


scenarios = {
    "ALL_SUCCESS": [
        True,
        True,
        True,
    ],
    "PARTIAL_FAILURE": [
        True,
        False,
        True,
    ],
    "ALL_FAILURE": [
        False,
        False,
        False,
    ],
    "EMPTY": [],
}


direct_results = {}


try:

    for name, fake_results in scenarios.items():

        def fake_parallel(
            df,
            proxies=None,
            output_path=".",
            n_jobs=None,
            verbose=None,
            limit=None,
            _results=fake_results,
        ):
            return list(
                _results
            )


        eli_scraper.scrape_documents_parallel = (
            fake_parallel
        )


        print()
        print("-" * 120)
        print(name)
        print("-" * 120)


        result = eli_scraper.run(
            df_links,
            proxies={},
            limit=None,
        )


        direct_results[name] = result


        print(
            "Retour run() :",
            result,
        )

        print(
            "Type :",
            type(result).__name__,
        )

        print(
            "Nombre succès :",
            sum(
                value is True
                for value in result
            ),
        )

        print(
            "Nombre échecs :",
            sum(
                value is False
                for value in result
            ),
        )


finally:

    eli_scraper.scrape_documents_parallel = (
        old_scrape_parallel
    )

    config.ensure_directories = (
        old_ensure
    )


# =============================================================================
# PARTIE B — CONTRAT main.run_pipeline()
#
# Aucun réseau.
#
# On laisse Stage2 retourner les listes ci-dessus et on vérifie si
# main utilise réellement leur contenu.
# =============================================================================

print()
print("=" * 120)
print("PARTIE B — main.run_pipeline")
print("=" * 120)


old_validate = config.validate_config
old_ensure = config.ensure_directories

old_load = main._load_step1_result
old_eli_run = main.eli_scraper.run
old_xml_run = main.xml_parser.run
old_chunk_run = main.chunking.run


def fake_validate(
    require_excel=True,
):
    return []


def fake_main_ensure():
    pass


def fake_load():
    return df_links.copy()


pipeline_results = {}


try:

    config.validate_config = (
        fake_validate
    )

    config.ensure_directories = (
        fake_main_ensure
    )

    main._load_step1_result = (
        fake_load
    )


    for name, stage2_results in scenarios.items():

        calls = []


        def fake_eli_run(
            df,
            proxies=None,
            limit=None,
            _results=stage2_results,
        ):

            calls.append(
                (
                    "eli",
                    list(
                        _results
                    ),
                )
            )

            return list(
                _results
            )


        def fake_xml_run():

            calls.append(
                "xml"
            )

            return {}


        def fake_chunk_run():

            calls.append(
                "chunk"
            )

            return {}


        main.eli_scraper.run = (
            fake_eli_run
        )

        main.xml_parser.run = (
            fake_xml_run
        )

        main.chunking.run = (
            fake_chunk_run
        )


        print()
        print("-" * 120)
        print(name)
        print("-" * 120)


        result = main.run_pipeline(
            from_step=2,
            max_documents=None,
            with_confluence=False,
        )


        pipeline_results[name] = {
            "result": result,
            "calls": list(
                calls
            ),
        }


        print(
            "run_pipeline result :",
            result,
        )

        print(
            "calls :",
            calls,
        )


    # =========================================================================
    # CONTROLE : UNE EXCEPTION STAGE2
    #
    # Cela permet de distinguer :
    # - False retourné
    # - vraie exception
    # =========================================================================

    calls = []


    def fake_eli_exception(
        df,
        proxies=None,
        limit=None,
    ):

        calls.append(
            "eli_exception"
        )

        raise RuntimeError(
            "ECHEC STAGE2 SYNTHETIQUE"
        )


    main.eli_scraper.run = (
        fake_eli_exception
    )

    main.xml_parser.run = (
        lambda: calls.append(
            "xml"
        )
    )

    main.chunking.run = (
        lambda: calls.append(
            "chunk"
        )
    )


    print()
    print("-" * 120)
    print("EXCEPTION")
    print("-" * 120)


    exception_result = (
        main.run_pipeline(
            from_step=2,
            max_documents=None,
            with_confluence=False,
        )
    )


    print(
        "run_pipeline result :",
        exception_result,
    )

    print(
        "calls :",
        calls,
    )


finally:

    config.validate_config = (
        old_validate
    )

    config.ensure_directories = (
        old_ensure
    )

    main._load_step1_result = (
        old_load
    )

    main.eli_scraper.run = (
        old_eli_run
    )

    main.xml_parser.run = (
        old_xml_run
    )

    main.chunking.run = (
        old_chunk_run
    )


# =============================================================================
# ASSERTIONS DIAGNOSTIQUES
# =============================================================================

print()
print("=" * 120)
print("ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)


for name in scenarios:

    data = pipeline_results[
        name
    ]

    print()
    print(name)

    print(
        "  pipeline=True :",
        data[
            "result"
        ]
        is True,
    )

    print(
        "  Stage3 exécuté :",
        "xml"
        in data[
            "calls"
        ],
    )

    print(
        "  Stage4 exécuté :",
        "chunk"
        in data[
            "calls"
        ],
    )


print()
print(
    "Exception Stage2 fait échouer pipeline :",
    exception_result is False,
)


print()
print(
    "Exception empêche Stage3 :",
    "xml"
    not in calls,
)

print(
    "Exception empêche Stage4 :",
    "chunk"
    not in calls,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)