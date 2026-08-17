from pathlib import Path
import sys
import json
import tempfile


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.chunking as chunking


print("=" * 120)
print("TEST 19i — JSON VIDE INJECTE DANS STAGE4")
print("=" * 120)


# =============================================================================
# SAUVEGARDES
# =============================================================================

old_data_path = config.DATA_PATH
old_recursive = chunking.run_recursive_references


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

    reg_path = (
        input_path
        / "32013R0575"
    )

    json_dir = (
        reg_path
        / "json"
    )

    json_dir.mkdir(
        parents=True,
        exist_ok=True,
    )


    # =========================================================================
    # SORTIE EXACTE DU TYPE PRODUIT PAR TEST19h
    # =========================================================================

    source_json = (
        json_dir
        / "32013R0575.json"
    )

    source_json.write_text(
        "[]",
        encoding="utf-8",
    )


    chunked_json = (
        json_dir
        / "32013R0575_chunked.json"
    )


    print()
    print("=" * 120)
    print("AVANT STAGE4")
    print("=" * 120)

    print(
        "JSON source existe :",
        source_json.is_file(),
    )

    print(
        "Contenu source :",
        source_json.read_text(
            encoding="utf-8"
        ),
    )

    print(
        "Chunked existe avant :",
        chunked_json.is_file(),
    )


    # =========================================================================
    # NEUTRALISE UNIQUEMENT LA RECURSION
    #
    # Le chunking initial reste réel.
    # =========================================================================

    recursive_calls = []


    def fake_recursive(
        proxies=None,
        max_depth=None,
    ):

        recursive_calls.append(
            (
                proxies,
                max_depth,
            )
        )

        return {
            "disabled_for_test": True,
        }


    try:

        config.DATA_PATH = (
            data_path
        )

        chunking.run_recursive_references = (
            fake_recursive
        )


        # =====================================================================
        # VRAI chunking.run()
        # =====================================================================

        print()
        print("=" * 120)
        print("EXECUTION chunking.run")
        print("=" * 120)


        result = (
            chunking.run()
        )


        print()
        print(
            "Retour Stage4 :",
            result,
        )


        # =====================================================================
        # ETAT APRES
        # =====================================================================

        print()
        print("=" * 120)
        print("APRES STAGE4")
        print("=" * 120)


        print(
            "Chunked existe après :",
            chunked_json.is_file(),
        )


        if chunked_json.is_file():

            raw = chunked_json.read_text(
                encoding="utf-8"
            )

            print(
                "Contenu brut chunked :",
                raw,
            )

            try:

                chunks = json.loads(
                    raw
                )

            except Exception as exc:

                print(
                    "Erreur JSON :",
                    repr(exc),
                )

                chunks = None

        else:

            chunks = None


        print(
            "Type chunks :",
            (
                type(chunks).__name__
                if chunks is not None
                else None
            ),
        )


        print(
            "Nombre chunks :",
            (
                len(chunks)
                if isinstance(
                    chunks,
                    list,
                )
                else None
            ),
        )


        # =====================================================================
        # INITIAL_CHUNKS
        # =====================================================================

        initial_chunks = (
            result.get(
                "initial_chunks"
            )
            if isinstance(
                result,
                dict,
            )
            else None
        )


        print()
        print("=" * 120)
        print("SUMMARY STAGE4")
        print("=" * 120)


        print(
            "initial_chunks :",
            initial_chunks,
        )

        print(
            "recursive :",
            (
                result.get(
                    "recursive"
                )
                if isinstance(
                    result,
                    dict,
                )
                else None
            ),
        )


        # =====================================================================
        # ASSERTIONS
        # =====================================================================

        print()
        print("=" * 120)
        print("ASSERTIONS DIAGNOSTIQUES")
        print("=" * 120)


        print(
            "JSON vide accepté par Stage4 :",
            isinstance(
                initial_chunks,
                dict,
            ),
        )


        print(
            "_chunked.json créé :",
            chunked_json.is_file(),
        )


        print(
            "_chunked.json contient liste vide :",
            chunks == [],
        )


        print(
            "0 chunk produit :",
            (
                isinstance(
                    chunks,
                    list,
                )
                and len(
                    chunks
                )
                == 0
            ),
        )


        print(
            "Stage4 retourne une structure normale :",
            isinstance(
                result,
                dict,
            ),
        )


        print(
            "Récursion appelée après JSON vide :",
            len(
                recursive_calls
            )
            == 1,
        )


    finally:

        config.DATA_PATH = (
            old_data_path
        )

        chunking.run_recursive_references = (
            old_recursive
        )


print()
print("=" * 120)
print("FIN")
print("=" * 120)