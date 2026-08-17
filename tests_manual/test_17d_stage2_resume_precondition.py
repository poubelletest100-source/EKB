from pathlib import Path
import sys
import tempfile
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import main
import config


print("=" * 120)
print("TEST 17d — PRECONDITION REPRISE STAGE 2")
print("=" * 120)


# =============================================================================
# SAUVEGARDES
# =============================================================================

old_ref = config.REF_FILE_PATH
old_rts = config.RTS_LINKS_FILE

old_ensure = config.ensure_directories

old_eli = main.eli_scraper.run
old_xml = main.xml_parser.run
old_chunk = main.chunking.run


# =============================================================================
# EXECUTION
# =============================================================================

def execute_case(
    label,
    ref_exists,
    rts_exists,
):

    print()
    print("=" * 120)
    print(label)
    print("=" * 120)


    with tempfile.TemporaryDirectory() as tmp:

        root = Path(tmp)

        ref_path = (
            root
            / "TEXTS_EURLEX.xlsx"
        )

        rts_path = (
            root
            / "RTS_links.xlsx"
        )


        # ---------------------------------------------------------------------
        # Excel source
        # ---------------------------------------------------------------------

        if ref_exists:

            pd.DataFrame(
                [
                    {
                        "Type": "Directive",
                        "Year": 2013,
                        "Number": 36,
                    }
                ]
            ).to_excel(
                ref_path,
                index=False,
            )


        # ---------------------------------------------------------------------
        # Résultat Stage1
        # ---------------------------------------------------------------------

        if rts_exists:

            pd.DataFrame(
                [
                    {
                        "Type": "Directive",
                        "Year": 2013,
                        "Number": 36,
                        "marker": "RTS_RESULT",
                    }
                ]
            ).to_excel(
                rts_path,
                index=False,
            )


        calls = []


        def fake_ensure():

            calls.append(
                "ensure_directories"
            )


        def fake_eli(
            df_links,
            proxies=None,
            limit=None,
        ):

            marker = (
                df_links[
                    "marker"
                ].iloc[0]
                if "marker"
                in df_links.columns
                else "REF_FILE"
            )

            calls.append(
                (
                    "eli",
                    marker,
                )
            )

            return []


        def fake_xml():

            calls.append(
                "xml"
            )

            return {}


        def fake_chunk():

            calls.append(
                "chunk"
            )

            return {}


        try:

            config.REF_FILE_PATH = (
                ref_path
            )

            config.RTS_LINKS_FILE = (
                rts_path
            )

            config.ensure_directories = (
                fake_ensure
            )

            main.eli_scraper.run = (
                fake_eli
            )

            main.xml_parser.run = (
                fake_xml
            )

            main.chunking.run = (
                fake_chunk
            )


            print(
                "REF_FILE_PATH existe :",
                ref_path.is_file(),
            )

            print(
                "RTS_LINKS_FILE existe :",
                rts_path.is_file(),
            )


            validation = (
                config.validate_config(
                    require_excel=True
                )
            )


            print(
                "validate_config(True) :",
                validation,
            )


            result = (
                main.run_pipeline(
                    from_step=2,
                    max_documents=1,
                    with_confluence=False,
                )
            )


            print(
                "run_pipeline result :",
                result,
            )

            print(
                "calls :",
                calls,
            )


            return {
                "result": result,
                "calls": calls,
                "validation": validation,
            }


        finally:

            config.REF_FILE_PATH = (
                old_ref
            )

            config.RTS_LINKS_FILE = (
                old_rts
            )

            config.ensure_directories = (
                old_ensure
            )

            main.eli_scraper.run = (
                old_eli
            )

            main.xml_parser.run = (
                old_xml
            )

            main.chunking.run = (
                old_chunk
            )


# =============================================================================
# CAS
# =============================================================================

case_a = execute_case(
    "CAS A — REF PRESENT / RTS PRESENT",
    ref_exists=True,
    rts_exists=True,
)


case_b = execute_case(
    "CAS B — REF ABSENT / RTS PRESENT",
    ref_exists=False,
    rts_exists=True,
)


case_c = execute_case(
    "CAS C — REF PRESENT / RTS ABSENT",
    ref_exists=True,
    rts_exists=False,
)


case_d = execute_case(
    "CAS D — REF ABSENT / RTS ABSENT",
    ref_exists=False,
    rts_exists=False,
)


# =============================================================================
# SYNTHESE
# =============================================================================

print()
print("=" * 120)
print("SYNTHESE")
print("=" * 120)


for name, result in [
    ("A", case_a),
    ("B", case_b),
    ("C", case_c),
    ("D", case_d),
]:

    print()

    print(
        "CAS",
        name,
    )

    print(
        "  validation :",
        result[
            "validation"
        ],
    )

    print(
        "  result :",
        result[
            "result"
        ],
    )

    print(
        "  calls :",
        result[
            "calls"
        ],
    )


print()
print("=" * 120)
print("ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)


print(
    "A — RTS utilisé prioritairement :",
    (
        case_a["result"] is True
        and (
            "eli",
            "RTS_RESULT",
        )
        in case_a["calls"]
    ),
)


print(
    "B — RTS existe mais reprise bloquée par REF absent :",
    (
        case_b["result"] is False
        and bool(
            case_b[
                "validation"
            ]
        )
    ),
)


print(
    "B — Stage2 jamais atteint malgré RTS disponible :",
    not any(
        isinstance(call, tuple)
        and call[0] == "eli"
        for call in case_b[
            "calls"
        ]
    ),
)


print(
    "C — fallback REF fonctionne :",
    (
        case_c["result"] is True
        and (
            "eli",
            "REF_FILE",
        )
        in case_c["calls"]
    ),
)


print(
    "D — absence des deux bloque correctement :",
    case_d["result"] is False,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)