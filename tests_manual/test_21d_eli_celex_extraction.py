from __future__ import annotations

from pathlib import Path
import inspect
import re
import sys

from bs4 import BeautifulSoup


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules import eli_scraper


ELIS = [
    "http://data.europa.eu/eli/reg/2013/575/2026-06-26",
    "http://data.europa.eu/eli/reg_impl/2015/2344/oj",
    "http://data.europa.eu/eli/reg_impl/2022/2365/oj",
    "http://data.europa.eu/eli/reg_impl/2023/313/oj",
    "http://data.europa.eu/eli/reg_del/2024/1085/oj",
    "http://data.europa.eu/eli/reg_del/2014/529/2015-07-09",
]


print("=" * 120)
print("TEST 21d — EXTRACTION CELEX DEPUIS ELI")
print("=" * 120)


# =============================================================================
# FONCTIONS RUNTIME PERTINENTES
# =============================================================================

print()
print("=" * 120)
print("FONCTIONS RUNTIME CONTENANT CELEX / ELI")
print("=" * 120)


for name in sorted(dir(eli_scraper)):

    if (
        "celex" not in name.lower()
        and
        "eli" not in name.lower()
    ):
        continue

    obj = getattr(
        eli_scraper,
        name,
    )

    if not callable(obj):
        continue

    try:
        source = inspect.getsource(obj)
    except Exception:
        continue

    if (
        "celex" in source.lower()
        or "eli" in source.lower()
    ):

        print()
        print("-" * 120)
        print(name)
        print("-" * 120)
        print(source)


# =============================================================================
# HELPER META
# =============================================================================

def show_meta(
    soup: BeautifulSoup,
    property_name: str,
):

    matches = soup.find_all(
        "meta",
        attrs={
            "property": property_name,
        },
    )

    print(
        property_name,
        "count=",
        len(matches),
    )

    for index, meta in enumerate(
        matches,
        start=1,
    ):

        print(
            f"  [{index}]",
            "about=",
            meta.get("about"),
            "resource=",
            meta.get("resource"),
            "content=",
            meta.get("content"),
            "value=",
            meta.get("value"),
        )


# =============================================================================
# INSPECTION DES 6 ELI
# =============================================================================

for eli_url in ELIS:

    print()
    print()
    print("=" * 120)
    print("ELI :", eli_url)
    print("=" * 120)

    session = eli_scraper.build_session(
        proxies=None
    )

    try:

        response = session.get(
            eli_url,
            timeout=config.REQUEST_TIMEOUT,
            headers={
                "Accept":
                    "text/html,application/xhtml+xml,*/*;q=0.8"
            },
        )

        print(
            "HTTP STATUS :",
            response.status_code,
        )

        print(
            "FINAL URL :",
            response.url,
        )

        print(
            "REDIRECTS :",
            [
                (
                    item.status_code,
                    item.url,
                    item.headers.get("Location"),
                )
                for item in response.history
            ],
        )

        print(
            "CONTENT-TYPE :",
            response.headers.get(
                "Content-Type"
            ),
        )

        soup = BeautifulSoup(
            response.text,
            "lxml",
        )


        # ---------------------------------------------------------------------
        # LegalResource
        # ---------------------------------------------------------------------

        resources = (
            eli_scraper
            ._legal_resources(
                soup
            )
        )

        print()
        print(
            "LegalResource count :",
            len(resources),
        )

        for index, resource in enumerate(
            resources,
            start=1,
        ):

            print(
                f"  [{index}]",
                resource,
            )


        # ---------------------------------------------------------------------
        # META POTENTIELLEMENT UTILES
        # ---------------------------------------------------------------------

        print()
        print("META :")

        for prop in (
            "eli:id_local",
            "eli:uri_schema",
            "eli:number",
            "eli:date_document",
            "eli:type_document",
            "eli:has_expression",
            "eli:is_member_of",
            "cdm:resource_legal_id_celex",
            "cdm:resource_legal_id_celex-type",
        ):

            show_meta(
                soup,
                prop,
            )


        # ---------------------------------------------------------------------
        # RECHERCHE TEXTUELLE CELEX
        # ---------------------------------------------------------------------

        html = response.text

        celex_candidates = sorted(
            set(
                re.findall(
                    r"\b[0-9][0-9A-Z]{8,15}\b",
                    html,
                    flags=re.IGNORECASE,
                )
            )
        )


        plausible = [
            value.upper()
            for value in celex_candidates
            if re.fullmatch(
                r"3\d{4}[A-Z]\d+",
                value,
                flags=re.IGNORECASE,
            )
        ]


        print()
        print(
            "CELEX-like candidates count :",
            len(plausible),
        )

        for value in plausible[:50]:
            print(
                " ",
                value,
            )


        # ---------------------------------------------------------------------
        # APPEL DES HELPERS RUNTIME QUI PEUVENT PRENDRE 1 ARGUMENT
        # ---------------------------------------------------------------------

        print()
        print("HELPERS RUNTIME SUR ELI :")


        for name in sorted(
            dir(eli_scraper)
        ):

            if "celex" not in name.lower():
                continue

            function = getattr(
                eli_scraper,
                name,
            )

            if not callable(function):
                continue


            try:

                signature = inspect.signature(
                    function
                )

            except Exception:
                continue


            required = [
                parameter
                for parameter
                in signature.parameters.values()
                if (
                    parameter.default
                    is inspect.Parameter.empty
                    and parameter.kind
                    in (
                        inspect.Parameter.POSITIONAL_ONLY,
                        inspect.Parameter.POSITIONAL_OR_KEYWORD,
                    )
                )
            ]


            if len(required) != 1:
                continue


            for candidate_input_name, candidate_input in (
                ("ELI_URL", eli_url),
                ("HTML", html),
                ("SOUP", soup),
            ):

                try:

                    value = function(
                        candidate_input
                    )

                    print(
                        name,
                        "| input=",
                        candidate_input_name,
                        "=>",
                        repr(value),
                    )

                except Exception as exc:

                    print(
                        name,
                        "| input=",
                        candidate_input_name,
                        "=> ERROR",
                        repr(exc),
                    )


    finally:

        session.close()


print()
print("=" * 120)
print("FIN")
print("=" * 120)