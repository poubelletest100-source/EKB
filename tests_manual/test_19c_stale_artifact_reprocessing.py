from pathlib import Path
import sys
import json
import tempfile

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import main
import modules.xml_parser as xml_parser
import modules.chunking as chunking


print("=" * 120)
print("TEST 19c — ARTEFACT ANCIEN RETRAITE APRES ECHEC TOTAL STAGE2")
print("=" * 120)


# =============================================================================
# SAUVEGARDES
# =============================================================================

old_data_path = config.DATA_PATH

old_validate = config.validate_config
old_ensure = config.ensure_directories

old_load = main._load_step1_result
old_eli_run = main.eli_scraper.run

old_xml_safe = xml_parser.from_xml_to_json_safe
old_xml_parallel = xml_parser.Parallel
old_xml_delayed = xml_parser.delayed

old_recursive = chunking.run_recursive_references


# =============================================================================
# FAKE PARALLEL POUR STAGE3
#
# On garde le vrai process_all_regulations_parallel(),
# donc le vrai scan des répertoires.
# On neutralise seulement l'exécution parallèle.
# =============================================================================

def fake_delayed(func):

    def wrapper(*args, **kwargs):

        return (
            func,
            args,
            kwargs,
        )

    return wrapper


class FakeParallel:

    def __init__(
        self,
        *args,
        **kwargs,
    ):
        pass

    def __call__(
        self,
        tasks,
    ):

        results = []

        for func, args, kwargs in tasks:

            results.append(
                func(
                    *args,
                    **kwargs,
                )
            )

        return results


# =============================================================================
# EXECUTION TEMPORAIRE
# =============================================================================

with tempfile.TemporaryDirectory() as tmp:

    root = Path(tmp)

    data_path = (
        root
        / "data"
    )

    input_path = (
        data_path
        / "input"
    )

    old_regulation = (
        input_path
        / "32013R0575"
    )

    json_dir = (
        old_regulation
        / "json"
    )


    json_dir.mkdir(
        parents=True,
        exist_ok=True,
    )


    # =========================================================================
    # ARTEFACT ANCIEN
    #
    # Il existe AVANT le run courant.
    # =========================================================================

    old_json = (
        json_dir
        / "32013R0575.json"
    )


    old_document = [
        {
            "CELEX": "32013R0575",
            "Article_number": "OLD_ARTICLE",
            "Article_Title": "Old stale article",
            "text": (
                "OLD_STALE_ARTIFACT "
                + (
                    "This content existed before the current failed Stage 2. "
                    * 40
                )
            ),
        }
    ]


    old_json.write_text(
        json.dumps(
            old_document,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


    print()
    print("=" * 120)
    print("ETAT AVANT PIPELINE")
    print("=" * 120)

    print(
        "Ancien JSON existe :",
        old_json.is_file(),
    )

    print(
        "Ancien JSON :",
        old_json,
    )


    chunked_json = (
        json_dir
        / "32013R0575_chunked.json"
    )


    print(
        "Chunked existe avant run :",
        chunked_json.is_file(),
    )


    # =========================================================================
    # DATAFRAME STAGE1 SYNTHETIQUE
    # =========================================================================

    df_links = pd.DataFrame(
        [
            {
                "Type": "Directive",
                "Year": 2013,
                "Number": 36,
            },
            {
                "Type": "Regulation",
                "Year": 2014,
                "Number": 530,
            },
            {
                "Type": "Regulation",
                "Year": 2017,
                "Number": 1486,
            },
        ]
    )


    stage3_seen = []
    calls = []


    # =========================================================================
    # STUBS ORCHESTRATEUR
    # =========================================================================

    def fake_validate(
        require_excel=True,
    ):

        return []


    def fake_ensure():

        input_path.mkdir(
            parents=True,
            exist_ok=True,
        )


    def fake_load():

        return df_links.copy()


    def fake_eli_run(
        df,
        proxies=None,
        limit=None,
    ):

        calls.append(
            (
                "eli",
                [
                    False,
                    False,
                    False,
                ],
            )
        )

        return [
            False,
            False,
            False,
        ]


    # =========================================================================
    # STAGE3
    #
    # On laisse xml_parser.run() et
    # process_all_regulations_parallel() réels.
    #
    # Seule la conversion effective XML -> JSON est remplacée.
    # Cela permet d'observer quels dossiers le vrai scanner sélectionne.
    # =========================================================================

    def fake_from_xml_to_json_safe(
        data_path_arg,
        regulation_id,
    ):

        regulation_id = str(
            regulation_id
        )

        stage3_seen.append(
            regulation_id
        )

        calls.append(
            (
                "xml_scan",
                regulation_id,
            )
        )

        return True


    # =========================================================================
    # STAGE4
    #
    # chunking.run() reste réel.
    # chunk_all_json_files() reste réel.
    #
    # Seule la récursion de références est neutralisée.
    # =========================================================================

    def fake_recursive(
        proxies=None,
        max_depth=None,
    ):

        calls.append(
            "recursive_disabled"
        )

        return {
            "disabled_for_test": True,
        }


    try:

        # ---------------------------------------------------------------------
        # CONFIG TEMPORAIRE
        # ---------------------------------------------------------------------

        config.DATA_PATH = (
            data_path
        )


        config.validate_config = (
            fake_validate
        )

        config.ensure_directories = (
            fake_ensure
        )


        # ---------------------------------------------------------------------
        # MAIN
        # ---------------------------------------------------------------------

        main._load_step1_result = (
            fake_load
        )

        main.eli_scraper.run = (
            fake_eli_run
        )


        # ---------------------------------------------------------------------
        # XML PARSER
        # ---------------------------------------------------------------------

        xml_parser.from_xml_to_json_safe = (
            fake_from_xml_to_json_safe
        )

        xml_parser.Parallel = (
            FakeParallel
        )

        xml_parser.delayed = (
            fake_delayed
        )


        # ---------------------------------------------------------------------
        # CHUNKING
        # ---------------------------------------------------------------------

        chunking.run_recursive_references = (
            fake_recursive
        )


        # =====================================================================
        # RUN COURANT
        #
        # Stage2 = échec total.
        # Stage3/4 sont ensuite autorisés par main.
        # =====================================================================

        print()
        print("=" * 120)
        print("EXECUTION PIPELINE")
        print("=" * 120)


        result = main.run_pipeline(
            from_step=2,
            max_documents=None,
            with_confluence=False,
        )


        # =====================================================================
        # ETAT APRES
        # =====================================================================

        print()
        print("=" * 120)
        print("ETAT APRES PIPELINE")
        print("=" * 120)


        print(
            "run_pipeline result :",
            result,
        )

        print(
            "Stage3 a vu :",
            stage3_seen,
        )

        print(
            "Chunked existe après run :",
            chunked_json.is_file(),
        )


        # =====================================================================
        # LECTURE CHUNKED
        # =====================================================================

        if chunked_json.is_file():

            chunks = json.loads(
                chunked_json.read_text(
                    encoding="utf-8"
                )
            )

        else:

            chunks = []


        print(
            "Nombre chunks produits :",
            len(
                chunks
            ),
        )


        stale_chunks = [
            chunk
            for chunk in chunks
            if "OLD_STALE_ARTIFACT"
            in str(
                chunk.get(
                    "text",
                    "",
                )
            )
        ]


        print(
            "Chunks contenant OLD_STALE_ARTIFACT :",
            len(
                stale_chunks
            ),
        )


        if stale_chunks:

            print(
                "Premier chunk stale :",
                stale_chunks[
                    0
                ].get(
                    "text",
                    "",
                )[:250],
            )


        print()
        print(
            "Calls :",
            calls,
        )


        # =====================================================================
        # TIMESTAMPS / PREEXISTENCE
        # =====================================================================

        print()
        print("=" * 120)
        print("PREUVE DE PREEXISTENCE")
        print("=" * 120)


        print(
            "Le fichier source stale existait avant le run :",
            old_json.is_file(),
        )

        print(
            "Le fichier chunked n'existait pas avant le run :",
            True,
        )

        print(
            "Le fichier chunked existe maintenant :",
            chunked_json.is_file(),
        )


        # =====================================================================
        # ASSERTIONS DIAGNOSTIQUES
        # =====================================================================

        print()
        print("=" * 120)
        print("ASSERTIONS DIAGNOSTIQUES")
        print("=" * 120)


        print(
            "Stage2 = échec total :",
            (
                "eli",
                [
                    False,
                    False,
                    False,
                ],
            )
            in calls,
        )


        print(
            "Ancien dossier vu par Stage3 :",
            "32013R0575"
            in stage3_seen,
        )


        print(
            "Ancien JSON chunké par Stage4 :",
            chunked_json.is_file(),
        )


        print(
            "Contenu stale présent dans chunks :",
            len(
                stale_chunks
            )
            > 0,
        )


        print(
            "Pipeline retourne succès malgré Stage2 totalement en échec :",
            result is True,
        )


    finally:

        # ---------------------------------------------------------------------
        # RESTAURATION
        # ---------------------------------------------------------------------

        config.DATA_PATH = (
            old_data_path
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

        main.eli_scraper.run = (
            old_eli_run
        )


        xml_parser.from_xml_to_json_safe = (
            old_xml_safe
        )

        xml_parser.Parallel = (
            old_xml_parallel
        )

        xml_parser.delayed = (
            old_xml_delayed
        )


        chunking.run_recursive_references = (
            old_recursive
        )


print()
print("=" * 120)
print("FIN")
print("=" * 120)