from pathlib import Path
import sys
import json
import tempfile


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.xml_parser as xml_parser


print("=" * 120)
print("TEST 19h — NOTICE NON-FORMEX INJECTEE DANS STAGE3")
print("=" * 120)


# =============================================================================
# XML IDENTIQUE AU TYPE D'ARTEFACT PRODUIT PAR LE FALLBACK 19g
# =============================================================================

NOTICE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<NOTICE>
    <EXPRESSION>
        <ID_CELEX>32013R0575</ID_CELEX>
    </EXPRESSION>

    <SYNTHETIC_NOTICE_MARKER>
        THIS_IS_A_NOTICE_NOT_FORMEX
    </SYNTHETIC_NOTICE_MARKER>
</NOTICE>
"""


with tempfile.TemporaryDirectory() as tmp:

    root = Path(tmp)

    input_path = (
        root
        / "input"
    )

    reg_path = (
        input_path
        / "32013R0575"
    )

    xml_dir = (
        reg_path
        / "xml"
    )

    xml_dir.mkdir(
        parents=True,
        exist_ok=True,
    )


    # =========================================================================
    # FAUX XML DOCUMENTAIRE
    # =========================================================================

    notice_file = (
        xml_dir
        / "32013R0575.xml"
    )

    notice_file.write_text(
        NOTICE_XML,
        encoding="utf-8",
    )


    print()
    print("=" * 120)
    print("AVANT PARSING")
    print("=" * 120)

    print(
        "Notice existe :",
        notice_file.is_file(),
    )

    print(
        "Chemin :",
        notice_file,
    )


    # =========================================================================
    # VRAI Stage3 SAFE
    # =========================================================================

    print()
    print("=" * 120)
    print("EXECUTION from_xml_to_json_safe")
    print("=" * 120)


    result = (
        xml_parser.from_xml_to_json_safe(
            input_path,
            "32013R0575",
        )
    )


    print()
    print(
        "Retour :",
        result,
    )


    # =========================================================================
    # INVENTAIRE
    # =========================================================================

    print()
    print("=" * 120)
    print("FICHIERS APRES PARSING")
    print("=" * 120)


    files = sorted(
        p
        for p in reg_path.rglob("*")
        if p.is_file()
    )


    for path in files:

        print(
            path.relative_to(
                reg_path
            ),
        )


    # =========================================================================
    # JSON EVENTUEL
    # =========================================================================

    json_dir = (
        reg_path
        / "json"
    )


    json_files = (
        sorted(
            json_dir.glob(
                "*.json"
            )
        )
        if json_dir.exists()
        else []
    )


    print()
    print(
        "Nombre JSON produits :",
        len(
            json_files
        ),
    )


    json_payloads = {}


    for path in json_files:

        print()
        print(
            "JSON :",
            path.name,
        )

        try:

            payload = json.loads(
                path.read_text(
                    encoding="utf-8"
                )
            )

            json_payloads[
                path.name
            ] = payload


            print(
                "Type payload :",
                type(
                    payload
                ).__name__,
            )


            if isinstance(
                payload,
                list,
            ):

                print(
                    "Nombre éléments :",
                    len(
                        payload
                    ),
                )


                for index, item in enumerate(
                    payload[:5],
                    start=1,
                ):

                    print()
                    print(
                        "ELEMENT",
                        index,
                    )

                    print(
                        item
                    )


            elif isinstance(
                payload,
                dict,
            ):

                print(
                    "Clés :",
                    list(
                        payload.keys()
                    ),
                )


        except Exception as exc:

            print(
                "Erreur lecture JSON :",
                repr(
                    exc
                ),
            )


    # =========================================================================
    # TXT EVENTUEL
    # =========================================================================

    txt_files = sorted(
        p
        for p in reg_path.rglob(
            "*.txt"
        )
        if p.is_file()
    )


    print()
    print("=" * 120)
    print("TXT PRODUITS")
    print("=" * 120)


    for path in txt_files:

        print(
            path.relative_to(
                reg_path
            ),
        )

        content = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        print(
            content[:1000]
        )


    # =========================================================================
    # RECHERCHE DU MARQUEUR NOTICE
    # =========================================================================

    marker_in_json = False

    for path in json_files:

        text = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        if (
            "THIS_IS_A_NOTICE_NOT_FORMEX"
            in text
        ):

            marker_in_json = True


    marker_in_txt = False

    for path in txt_files:

        text = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        if (
            "THIS_IS_A_NOTICE_NOT_FORMEX"
            in text
        ):

            marker_in_txt = True


    print()
    print("=" * 120)
    print("ASSERTIONS DIAGNOSTIQUES")
    print("=" * 120)


    print(
        "Parser considère l'opération réussie :",
        result is True,
    )


    print(
        "JSON produit :",
        len(
            json_files
        )
        > 0,
    )


    print(
        "Marqueur NOTICE propagé dans JSON :",
        marker_in_json,
    )


    print(
        "Marqueur NOTICE propagé dans TXT :",
        marker_in_txt,
    )


    print(
        "Notice non-FORMEX présente sous xml/ :",
        notice_file.is_file(),
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)