from pathlib import Path
import sys
import json
import tempfile


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.chunking as chunking


TARGET_REF = (
    "Directive",
    2013,
    36,
)

BASE_CELEX = "32013L0036"

CONSOLIDATED_CELEX = (
    "02013L0036-20260101"
)


# =============================================================================
# OUTILS
# =============================================================================

def make_source_corpus(
    root: Path,
):
    """
    Crée un document source contenant un CELEX explicite,
    afin que la baseline actuelle le détecte réellement.
    """

    source_json_dir = (
        root
        / "input"
        / "source"
        / "json"
    )

    source_json_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    path = (
        source_json_dir
        / "source.json"
    )

    path.write_text(
        json.dumps(
            [
                {
                    "metadata": {
                        "Article_number": "1",
                    },
                    "text": (
                        "Synthetic explicit reference "
                        "CELEX:32013L0036."
                    ),
                }
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return path


def execute_case(
    label,
    existing_folder=None,
    scraper_created_folder=None,
    max_depth=4,
):
    """
    Exécute run_recursive_references avec :
    - config temporaire ;
    - scraper réseau remplacé ;
    - parser remplacé ;
    - chunk_json_file remplacé.

    Aucun accès réseau.
    """

    print()
    print("=" * 120)
    print(label)
    print("=" * 120)


    with tempfile.TemporaryDirectory() as tmp:

        tmp_root = Path(tmp)

        data_path = (
            tmp_root
            / "input"
        )

        data_path.mkdir(
            parents=True,
            exist_ok=True,
        )


        # ---------------------------------------------------------------------
        # Document source contenant CELEX:32013L0036
        # ---------------------------------------------------------------------

        source_path = make_source_corpus(
            tmp_root
        )


        # ---------------------------------------------------------------------
        # Dossier considéré comme déjà existant avant récursion
        # ---------------------------------------------------------------------

        if existing_folder:

            (
                data_path
                / existing_folder
            ).mkdir(
                parents=True,
                exist_ok=True,
            )


        # ---------------------------------------------------------------------
        # Historique des appels
        # ---------------------------------------------------------------------

        scrape_calls = []
        parser_calls = []
        chunk_calls = []


        # ---------------------------------------------------------------------
        # Sauvegarde runtime
        # ---------------------------------------------------------------------

        old_data_path = config.DATA_PATH
        old_inputs_folder = config.INPUTS_FOLDER

        original_scrape = (
            chunking.eli_scraper.scrape_from_tuple
        )

        original_parse = (
            chunking.xml_parser.process_all_regulations_parallel
        )

        original_chunk_json = (
            chunking.chunk_json_file
        )


        # ---------------------------------------------------------------------
        # Faux scraper
        # ---------------------------------------------------------------------

        def fake_scrape(
            ref,
            proxies=None,
            output_path=None,
        ):

            scrape_calls.append(
                ref
            )

            print(
                "[FAKE SCRAPER]",
                ref,
            )

            if scraper_created_folder:

                target = (
                    Path(output_path)
                    / scraper_created_folder
                )

                target.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                print(
                    "[FAKE SCRAPER] dossier créé :",
                    target.name,
                )

            return True


        # ---------------------------------------------------------------------
        # Faux parser
        # ---------------------------------------------------------------------

        def fake_parser(
            path,
            regulation_ids=None,
            **kwargs,
        ):

            ids = list(
                regulation_ids
                or []
            )

            parser_calls.append(
                ids
            )

            print(
                "[FAKE PARSER] regulation_ids =",
                ids,
            )

            return {
                reg_id: 1
                for reg_id
                in ids
            }


        # ---------------------------------------------------------------------
        # Faux chunk_json
        # ---------------------------------------------------------------------

        def fake_chunk_json(
            json_path,
            output_path=None,
        ):

            chunk_calls.append(
                str(json_path)
            )

            print(
                "[FAKE CHUNK]",
                json_path,
            )

            return []


        try:

            config.DATA_PATH = (
                tmp_root
            )

            config.INPUTS_FOLDER = (
                "input"
            )


            chunking.eli_scraper.scrape_from_tuple = (
                fake_scrape
            )

            chunking.xml_parser.process_all_regulations_parallel = (
                fake_parser
            )

            chunking.chunk_json_file = (
                fake_chunk_json
            )


            # -----------------------------------------------------------------
            # Etat initial
            # -----------------------------------------------------------------

            refs_before = (
                chunking.collect_all_references(
                    data_path
                )
            )

            known_before = (
                chunking._known_regulation_ids(
                    data_path
                )
            )


            print()
            print(
                "Références avant :",
                refs_before,
            )

            print(
                "Known avant :",
                sorted(
                    known_before
                ),
            )

            print(
                "_tuple_to_celex(TARGET_REF) :",
                chunking._tuple_to_celex(
                    TARGET_REF
                ),
            )


            # -----------------------------------------------------------------
            # Vraie fonction runtime
            # -----------------------------------------------------------------

            summary = (
                chunking.run_recursive_references(
                    proxies={},
                    max_depth=max_depth,
                )
            )


            known_after = (
                chunking._known_regulation_ids(
                    data_path
                )
            )


            print()
            print(
                "Résumé :",
                summary,
            )

            print(
                "Known après :",
                sorted(
                    known_after
                ),
            )

            print(
                "Scrape calls :",
                scrape_calls,
            )

            print(
                "Parser calls :",
                parser_calls,
            )

            print(
                "Chunk calls :",
                chunk_calls,
            )

            print(
                "Nombre scrape calls :",
                len(
                    scrape_calls
                ),
            )

            print(
                "Nombre parser calls :",
                len(
                    parser_calls
                ),
            )

            print(
                "Nombre chunk calls :",
                len(
                    chunk_calls
                ),
            )


            return {
                "summary": summary,
                "scrape_calls": list(
                    scrape_calls
                ),
                "parser_calls": list(
                    parser_calls
                ),
                "chunk_calls": list(
                    chunk_calls
                ),
                "known_before": set(
                    known_before
                ),
                "known_after": set(
                    known_after
                ),
            }


        finally:

            config.DATA_PATH = (
                old_data_path
            )

            config.INPUTS_FOLDER = (
                old_inputs_folder
            )

            chunking.eli_scraper.scrape_from_tuple = (
                original_scrape
            )

            chunking.xml_parser.process_all_regulations_parallel = (
                original_parse
            )

            chunking.chunk_json_file = (
                original_chunk_json
            )


# =============================================================================
# HEADER
# =============================================================================

print("=" * 120)
print("TEST 16d — IDENTITE DOSSIER BASE / CONSOLIDE")
print("=" * 120)

print(
    "TARGET_REF :",
    TARGET_REF,
)

print(
    "BASE_CELEX :",
    BASE_CELEX,
)

print(
    "CONSOLIDATED_CELEX :",
    CONSOLIDATED_CELEX,
)


# =============================================================================
# CAS A
#
# Le dossier CELEX base existe déjà.
#
# Attendu :
# - référence connue ;
# - 0 scraper.
# =============================================================================

case_a = execute_case(
    label=(
        "CAS A — DOSSIER BASE DEJA PRESENT"
    ),
    existing_folder=BASE_CELEX,
    scraper_created_folder=None,
    max_depth=4,
)


# =============================================================================
# CAS B
#
# Seul le dossier consolidé existe déjà.
#
# Question :
# run_recursive_references le considère-t-il comme représentant
# le même acte ?
# =============================================================================

case_b = execute_case(
    label=(
        "CAS B — DOSSIER CONSOLIDE DEJA PRESENT"
    ),
    existing_folder=CONSOLIDATED_CELEX,
    scraper_created_folder=None,
    max_depth=4,
)


# =============================================================================
# CAS C
#
# Aucun target présent au départ.
# Le faux scraper simule le comportement où l'ELI conduit
# à un dossier consolidé.
#
# Question :
# - downloaded incrémenté ?
# - new_ids vide ?
# - parser sans regulation_id ?
# - même ref réessayée aux profondeurs suivantes ?
# =============================================================================

case_c = execute_case(
    label=(
        "CAS C — SCRAPER CREE UNIQUEMENT "
        "UN DOSSIER CONSOLIDE"
    ),
    existing_folder=None,
    scraper_created_folder=CONSOLIDATED_CELEX,
    max_depth=4,
)


# =============================================================================
# CAS D
#
# Contrôle positif :
# le scraper crée exactement le dossier CELEX base attendu.
#
# Le pipeline devrait alors :
# - parser le document ;
# - ne pas retenter la référence ensuite.
# =============================================================================

case_d = execute_case(
    label=(
        "CAS D — SCRAPER CREE LE DOSSIER BASE ATTENDU"
    ),
    existing_folder=None,
    scraper_created_folder=BASE_CELEX,
    max_depth=4,
)


# =============================================================================
# SYNTHESE
# =============================================================================

print()
print("=" * 120)
print("SYNTHESE")
print("=" * 120)


def compact(
    name,
    result,
):

    print()

    print(name)

    print(
        "  scrape_calls :",
        len(
            result[
                "scrape_calls"
            ]
        ),
    )

    print(
        "  parser_calls :",
        result[
            "parser_calls"
        ],
    )

    print(
        "  chunk_calls :",
        len(
            result[
                "chunk_calls"
            ]
        ),
    )

    print(
        "  summary :",
        result[
            "summary"
        ],
    )


compact(
    "CAS A",
    case_a,
)

compact(
    "CAS B",
    case_b,
)

compact(
    "CAS C",
    case_c,
)

compact(
    "CAS D",
    case_d,
)


print()
print("=" * 120)
print("ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)


print(
    "A — dossier base évite téléchargement :",
    len(
        case_a[
            "scrape_calls"
        ]
    ) == 0,
)


print(
    "B — dossier consolidé évite téléchargement :",
    len(
        case_b[
            "scrape_calls"
        ]
    ) == 0,
)


print(
    "C — dossier consolidé produit "
    "au moins une nouvelle tentative :",
    len(
        case_c[
            "scrape_calls"
        ]
    ) >= 1,
)


print(
    "C — cible base jamais transmise au parser :",
    all(
        BASE_CELEX
        not in ids
        for ids
        in case_c[
            "parser_calls"
        ]
    ),
)


print(
    "C — référence retentée plusieurs fois :",
    len(
        case_c[
            "scrape_calls"
        ]
    ) > 1,
)


print(
    "D — dossier base transmis au parser :",
    any(
        BASE_CELEX
        in ids
        for ids
        in case_d[
            "parser_calls"
        ]
    ),
)


print(
    "D — scraper appelé une seule fois :",
    len(
        case_d[
            "scrape_calls"
        ]
    ) == 1,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)