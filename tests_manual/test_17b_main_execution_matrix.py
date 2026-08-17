from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import main
import config


print("=" * 120)
print("TEST 17b — MATRICE D'EXECUTION MAIN.PY")
print("=" * 120)


# =============================================================================
# SAUVEGARDES
# =============================================================================

original_validate = config.validate_config
original_ensure = config.ensure_directories

original_load_step1 = main._load_step1_result

original_rts_run = main.rts_download.run
original_eli_run = main.eli_scraper.run
original_xml_run = main.xml_parser.run
original_chunk_run = main.chunking.run
original_confluence_run = main.confluencer.run


# =============================================================================
# EXECUTION D'UN CAS
# =============================================================================

def execute_case(
    from_step,
    with_confluence,
    load_step1_raises=False,
):

    calls = []

    sentinel_df = object()


    def fake_validate(
        require_excel=True,
    ):

        calls.append(
            (
                "validate_config",
                require_excel,
            )
        )

        return []


    def fake_ensure():

        calls.append(
            (
                "ensure_directories",
            )
        )


    def fake_load_step1():

        calls.append(
            (
                "_load_step1_result",
            )
        )

        if load_step1_raises:

            raise FileNotFoundError(
                "SIMULATION : artefact Stage1 absent"
            )

        return sentinel_df


    def fake_rts():

        calls.append(
            (
                "stage1_rts_download",
            )
        )

        return sentinel_df


    def fake_eli(
        df_links,
        proxies=None,
        limit=None,
    ):

        calls.append(
            (
                "stage2_eli_scraper",
                df_links is sentinel_df,
                limit,
            )
        )

        return []


    def fake_xml():

        calls.append(
            (
                "stage3_xml_parser",
            )
        )

        return {}


    def fake_chunk():

        calls.append(
            (
                "stage4_chunking",
            )
        )

        return {}


    def fake_confluence():

        calls.append(
            (
                "stage5_confluence",
            )
        )

        return {}


    try:

        config.validate_config = fake_validate
        config.ensure_directories = fake_ensure

        main._load_step1_result = fake_load_step1

        main.rts_download.run = fake_rts
        main.eli_scraper.run = fake_eli
        main.xml_parser.run = fake_xml
        main.chunking.run = fake_chunk
        main.confluencer.run = fake_confluence


        result = main.run_pipeline(
            from_step=from_step,
            max_documents=7,
            with_confluence=with_confluence,
        )


        return {
            "result": result,
            "calls": calls,
        }


    finally:

        config.validate_config = original_validate
        config.ensure_directories = original_ensure

        main._load_step1_result = original_load_step1

        main.rts_download.run = original_rts_run
        main.eli_scraper.run = original_eli_run
        main.xml_parser.run = original_xml_run
        main.chunking.run = original_chunk_run
        main.confluencer.run = original_confluence_run


# =============================================================================
# MATRICE NORMALE
# =============================================================================

results = {}


print()
print("=" * 120)
print("MATRICE NORMALE")
print("=" * 120)


for from_step in range(1, 6):

    for with_confluence in [
        False,
        True,
    ]:

        result = execute_case(
            from_step=from_step,
            with_confluence=with_confluence,
            load_step1_raises=False,
        )

        results[
            (
                from_step,
                with_confluence,
            )
        ] = result


        print()
        print("-" * 120)

        print(
            "from_step =",
            from_step,
            "| with_confluence =",
            with_confluence,
        )

        print(
            "result =",
            result["result"],
        )

        print(
            "calls ="
        )

        for call in result["calls"]:

            print(
                "   ",
                call,
            )


# =============================================================================
# RESUME COMPACT
# =============================================================================

print()
print("=" * 120)
print("RESUME COMPACT")
print("=" * 120)


for key, result in results.items():

    from_step, with_confluence = key

    names = [
        call[0]
        for call in result[
            "calls"
        ]
    ]


    print(
        f"from_step={from_step}",
        f"confluence={with_confluence}",
        "->",
        names,
    )


# =============================================================================
# DEPENDANCE A _load_step1_result
#
# On simule un artefact Stage1 absent.
# =============================================================================

print()
print("=" * 120)
print("ARTEFACT STAGE1 ABSENT")
print("=" * 120)


failure_results = {}


for from_step in [
    2,
    3,
    4,
    5,
]:

    result = execute_case(
        from_step=from_step,
        with_confluence=(
            from_step == 5
        ),
        load_step1_raises=True,
    )

    failure_results[
        from_step
    ] = result


    print()
    print("-" * 120)

    print(
        "from_step =",
        from_step,
    )

    print(
        "result =",
        result[
            "result"
        ],
    )

    print(
        "calls =",
        result[
            "calls"
        ],
    )


# =============================================================================
# ASSERTIONS DIAGNOSTIQUES
# =============================================================================

print()
print("=" * 120)
print("ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)


def call_names(result):

    return [
        call[0]
        for call in result[
            "calls"
        ]
    ]


# -----------------------------------------------------------------------------
# Stage1
# -----------------------------------------------------------------------------

print(
    "from_step=1 n'appelle pas _load_step1_result :",
    "_load_step1_result"
    not in call_names(
        results[
            (
                1,
                False,
            )
        ]
    ),
)


# -----------------------------------------------------------------------------
# Stage2
# -----------------------------------------------------------------------------

print(
    "from_step=2 charge Stage1 puis exécute Stage2 :",
    (
        "_load_step1_result"
        in call_names(
            results[
                (
                    2,
                    False,
                )
            ]
        )
        and
        "stage2_eli_scraper"
        in call_names(
            results[
                (
                    2,
                    False,
                )
            ]
        )
    ),
)


# -----------------------------------------------------------------------------
# Stage3
# -----------------------------------------------------------------------------

print(
    "from_step=3 charge Stage1 inutilement :",
    (
        "_load_step1_result"
        in call_names(
            results[
                (
                    3,
                    False,
                )
            ]
        )
        and
        "stage2_eli_scraper"
        not in call_names(
            results[
                (
                    3,
                    False,
                )
            ]
        )
    ),
)


# -----------------------------------------------------------------------------
# Stage4
# -----------------------------------------------------------------------------

print(
    "from_step=4 charge Stage1 inutilement :",
    (
        "_load_step1_result"
        in call_names(
            results[
                (
                    4,
                    False,
                )
            ]
        )
        and
        "stage4_chunking"
        in call_names(
            results[
                (
                    4,
                    False,
                )
            ]
        )
    ),
)


# -----------------------------------------------------------------------------
# Stage5 sans flag
# -----------------------------------------------------------------------------

names_5_false = call_names(
    results[
        (
            5,
            False,
        )
    ]
)


print(
    "from_step=5 sans --with-confluence n'exécute aucun stage métier :",
    all(
        name
        not in names_5_false
        for name in [
            "stage1_rts_download",
            "stage2_eli_scraper",
            "stage3_xml_parser",
            "stage4_chunking",
            "stage5_confluence",
        ]
    ),
)


print(
    "from_step=5 sans --with-confluence retourne pourtant succès :",
    results[
        (
            5,
            False,
        )
    ][
        "result"
    ]
    is True,
)


# -----------------------------------------------------------------------------
# Stage5 avec flag
# -----------------------------------------------------------------------------

print(
    "from_step=5 avec Confluence exécute uniquement Stage5 métier :",
    (
        "stage5_confluence"
        in call_names(
            results[
                (
                    5,
                    True,
                )
            ]
        )
        and
        all(
            name
            not in call_names(
                results[
                    (
                        5,
                        True,
                    )
                ]
            )
            for name in [
                "stage1_rts_download",
                "stage2_eli_scraper",
                "stage3_xml_parser",
                "stage4_chunking",
            ]
        )
    ),
)


# -----------------------------------------------------------------------------
# Dépendance artificielle Stage1
# -----------------------------------------------------------------------------

for from_step in [
    3,
    4,
    5,
]:

    print(
        f"from_step={from_step} échoue si _load_step1_result échoue :",
        failure_results[
            from_step
        ][
            "result"
        ]
        is False,
    )


# -----------------------------------------------------------------------------
# max_documents
# -----------------------------------------------------------------------------

eli_calls = [
    call
    for call in results[
        (
            2,
            False,
        )
    ][
        "calls"
    ]
    if call[0]
    == "stage2_eli_scraper"
]


print(
    "max_documents=7 transmis à Stage2 :",
    (
        len(
            eli_calls
        )
        == 1
        and eli_calls[0][2]
        == 7
    ),
)


# =============================================================================
# VALIDATION require_excel
# =============================================================================

print()
print("=" * 120)
print("require_excel TRANSMIS A validate_config")
print("=" * 120)


for from_step in range(1, 6):

    result = results[
        (
            from_step,
            False,
        )
    ]

    validations = [
        call
        for call in result[
            "calls"
        ]
        if call[0]
        == "validate_config"
    ]

    print(
        "from_step",
        from_step,
        "->",
        validations,
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)