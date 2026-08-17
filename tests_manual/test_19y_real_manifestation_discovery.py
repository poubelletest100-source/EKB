from __future__ import annotations

from pathlib import Path
import inspect
import sys

from bs4 import BeautifulSoup


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19y — DECOUVERTE REELLE DES MANIFESTATIONS EUR-LEX — LECTURE SEULE")
print("=" * 120)


REFERENCE_DATE = "2026-08-14"


DOCUMENTS = [
    {
        "name": "CRR",
        "celex": "32013R0575",
        "doc_type": "Regulation",
        "year": 2013,
        "number": 575,
    },
    {
        "name": "CRD IV",
        "celex": "32013L0036",
        "doc_type": "Directive",
        "year": 2013,
        "number": 36,
    },
    {
        "name": "DORA",
        "celex": "32022R2554",
        "doc_type": "Regulation",
        "year": 2022,
        "number": 2554,
    },
    {
        "name": "EMIR",
        "celex": "32012R0648",
        "doc_type": "Regulation",
        "year": 2012,
        "number": 648,
    },
]


# =============================================================================
# RUNTIME INTROSPECTION
# =============================================================================

print()
print("=" * 120)
print("SIGNATURES RUNTIME")
print("=" * 120)


for name in [
    "_extract_celex_from_eli_page",
    "_parse_manifestations",
]:

    func = getattr(
        eli_scraper,
        name,
    )

    print()
    print(
        name,
        inspect.signature(func),
    )

    try:
        print(
            inspect.getsource(func)
        )
    except Exception as exc:
        print(
            "Source indisponible :",
            repr(exc),
        )


# =============================================================================
# HELPERS
# =============================================================================

def call_parse_manifestations(
    soup,
    notice_url,
):

    func = (
        eli_scraper._parse_manifestations
    )

    sig = inspect.signature(
        func
    )

    params = list(
        sig.parameters.keys()
    )


    # Cas runtime attendu : un seul argument soup.
    if len(params) == 1:

        return func(
            soup
        )


    # On reste robuste si le runtime demande aussi une URL de base.
    kwargs = {}

    for name in params:

        lname = name.lower()

        if (
            "soup" in lname
            or "notice" in lname
            and "url" not in lname
        ):
            kwargs[name] = soup

        elif (
            "url" in lname
            or "base" in lname
        ):
            kwargs[name] = notice_url

        else:
            raise RuntimeError(
                "Paramètre _parse_manifestations "
                f"non reconnu par le harnais : {name}"
            )

    return func(
        **kwargs
    )


def normalize_item(
    item,
):

    if isinstance(
        item,
        dict,
    ):

        return {
            "kind": "dict",
            "format": (
                item.get("format")
                or item.get("type")
                or item.get("media_type")
                or item.get("name")
            ),
            "url": (
                item.get("url")
                or item.get("href")
                or item.get("uri")
            ),
            "raw": item,
        }


    if isinstance(
        item,
        (tuple, list),
    ):

        return {
            "kind": type(
                item
            ).__name__,
            "format": (
                item[0]
                if len(item) >= 1
                else None
            ),
            "url": (
                item[1]
                if len(item) >= 2
                else None
            ),
            "raw": item,
        }


    return {
        "kind": type(
            item
        ).__name__,
        "format": getattr(
            item,
            "format",
            None,
        ),
        "url": getattr(
            item,
            "url",
            None,
        ),
        "raw": repr(
            item
        ),
    }


# =============================================================================
# SESSION REELLE EKB_rpc
# =============================================================================

session = eli_scraper.build_session(
    proxies=None
)


global_results = []


try:

    for document in DOCUMENTS:

        print()
        print("=" * 120)
        print(
            f"{document['name']} — {document['celex']}"
        )
        print("=" * 120)


        # =====================================================================
        # 1 — RESOLUTION ELI REELLE
        # =====================================================================

        selected_eli = (
            eli_scraper.find_eli(
                document[
                    "doc_type"
                ],
                document[
                    "year"
                ],
                document[
                    "number"
                ],
                proxies=None,
                reference_date=REFERENCE_DATE,
                session=session,
            )
        )


        print(
            "ELI sélectionné :",
            selected_eli,
        )


        if not selected_eli:

            print(
                "Aucun ELI trouvé."
            )

            global_results.append(
                {
                    "name": document[
                        "name"
                    ],
                    "celex": document[
                        "celex"
                    ],
                    "selected_eli": None,
                    "resolved_celex": None,
                    "manifestations": None,
                    "fallback_risk": None,
                    "error": "NO_ELI",
                }
            )

            continue


        # =====================================================================
        # 2 — PAGE ELI REELLE
        # =====================================================================

        eli_response = session.get(
            selected_eli,
            timeout=config.REQUEST_TIMEOUT,
            headers={
                "Accept": (
                    "text/html,"
                    "application/xhtml+xml,"
                    "*/*;q=0.8"
                )
            },
        )

        eli_response.raise_for_status()


        print(
            "ELI HTTP :",
            eli_response.status_code,
        )

        print(
            "ELI URL finale :",
            getattr(
                eli_response,
                "url",
                None,
            ),
        )

        print(
            "ELI Content-Type :",
            eli_response.headers.get(
                "Content-Type",
                "",
            ),
        )


        eli_soup = BeautifulSoup(
            eli_response.text,
            "lxml",
        )


        # =====================================================================
        # 3 — CELEX EXTRAIT PAR LE VRAI HELPER
        # =====================================================================

        resolved_celex = (
            eli_scraper._extract_celex_from_eli_page(
                eli_soup
            )
        )


        print()
        print(
            "CELEX source demandé :",
            document[
                "celex"
            ],
        )

        print(
            "CELEX extrait page ELI :",
            resolved_celex,
        )


        # =====================================================================
        # 4 — NOTICE XML EXACTEMENT COMME Stage2
        # =====================================================================

        notice_url = (
            f"{config.EURLEX_BASE_URL}"
            f"/legal-content/EN/TXT/XML/"
            f"?uri=CELEX:{resolved_celex}"
        )


        print(
            "Notice URL :",
            notice_url,
        )


        notice_response = session.get(
            notice_url,
            timeout=config.REQUEST_TIMEOUT,
        )

        notice_response.raise_for_status()


        print(
            "Notice HTTP :",
            notice_response.status_code,
        )

        print(
            "Notice URL finale :",
            getattr(
                notice_response,
                "url",
                None,
            ),
        )

        print(
            "Notice Content-Type :",
            notice_response.headers.get(
                "Content-Type",
                "",
            ),
        )

        print(
            "Notice taille octets :",
            len(
                notice_response.content
            ),
        )


        # IMPORTANT :
        # on reproduit volontairement le parser runtime actuel.
        notice_soup = BeautifulSoup(
            notice_response.content,
            "lxml",
        )


        # =====================================================================
        # 5 — VRAI _parse_manifestations()
        # =====================================================================

        parse_error = None
        manifestations = None


        try:

            manifestations = (
                call_parse_manifestations(
                    notice_soup,
                    notice_url,
                )
            )

        except Exception as exc:

            parse_error = exc


        print()
        print("-" * 120)
        print("RESULTAT _parse_manifestations")
        print("-" * 120)


        print(
            "Type retour :",
            (
                type(
                    manifestations
                ).__name__
                if manifestations
                is not None
                else None
            ),
        )

        print(
            "Erreur parsing :",
            (
                repr(
                    parse_error
                )
                if parse_error
                else None
            ),
        )


        # =====================================================================
        # AFFICHAGE GENERIQUE DU RETOUR
        # =====================================================================

        normalized = []


        if isinstance(
            manifestations,
            dict,
        ):

            print(
                "Clés retour :",
                list(
                    manifestations.keys()
                ),
            )

            print(
                "Retour brut :",
                manifestations,
            )


            # On essaie aussi de compter récursivement les valeurs.
            for key, value in manifestations.items():

                if isinstance(
                    value,
                    list,
                ):

                    for item in value:

                        normalized.append(
                            {
                                "container": key,
                                **normalize_item(
                                    item
                                ),
                            }
                        )

                else:

                    normalized.append(
                        {
                            "container": key,
                            **normalize_item(
                                value
                            ),
                        }
                    )


        elif isinstance(
            manifestations,
            list,
        ):

            print(
                "Nombre manifestations :",
                len(
                    manifestations
                ),
            )

            for item in manifestations:

                normalized.append(
                    normalize_item(
                        item
                    )
                )


        else:

            print(
                "Retour brut :",
                manifestations,
            )


        print()
        print("-" * 120)
        print("MANIFESTATIONS NORMALISEES")
        print("-" * 120)


        if not normalized:

            print(
                "Aucune manifestation normalisée."
            )


        for index, item in enumerate(
            normalized,
            start=1,
        ):

            print()
            print(
                f"MANIFESTATION {index}"
            )

            print(
                "Container :",
                item.get(
                    "container"
                ),
            )

            print(
                "Kind :",
                item.get(
                    "kind"
                ),
            )

            print(
                "Format :",
                item.get(
                    "format"
                ),
            )

            print(
                "URL :",
                item.get(
                    "url"
                ),
            )

            print(
                "Raw :",
                item.get(
                    "raw"
                ),
            )


        # =====================================================================
        # 6 — DIAGNOSTIC FALLBACK
        # =====================================================================

        if parse_error:

            manifestation_count = None
            fallback_risk = None

        elif isinstance(
            manifestations,
            list,
        ):

            manifestation_count = len(
                manifestations
            )

            fallback_risk = (
                manifestation_count
                == 0
            )

        elif isinstance(
            manifestations,
            dict,
        ):

            # Un dict non vide est considéré comme découverte.
            manifestation_count = len(
                normalized
            )

            fallback_risk = (
                manifestation_count
                == 0
            )

        else:

            manifestation_count = 0

            fallback_risk = True


        print()
        print("-" * 120)
        print("DIAGNOSTIC")
        print("-" * 120)


        print(
            "Manifestations découvertes :",
            manifestation_count,
        )

        print(
            "Aucune manifestation détectée :",
            fallback_risk,
        )

        print(
            "Fallback direct potentiellement déclenché :",
            fallback_risk,
        )

        print(
            "CELEX extrait différent du CELEX source :",
            resolved_celex
            != document[
                "celex"
            ],
        )


        global_results.append(
            {
                "name": document[
                    "name"
                ],
                "celex": document[
                    "celex"
                ],
                "selected_eli": selected_eli,
                "resolved_celex": resolved_celex,
                "manifestations": manifestation_count,
                "fallback_risk": fallback_risk,
                "parse_error": (
                    repr(
                        parse_error
                    )
                    if parse_error
                    else None
                ),
            }
        )


finally:

    session.close()


# =============================================================================
# SYNTHESE
# =============================================================================

print()
print("=" * 120)
print("SYNTHESE TEST 19y")
print("=" * 120)


for item in global_results:

    print()
    print(
        item[
            "name"
        ],
        "-",
        item[
            "celex"
        ],
    )

    print(
        "  selected_eli   :",
        item.get(
            "selected_eli"
        ),
    )

    print(
        "  resolved_celex :",
        item.get(
            "resolved_celex"
        ),
    )

    print(
        "  manifestations :",
        item.get(
            "manifestations"
        ),
    )

    print(
        "  fallback_risk  :",
        item.get(
            "fallback_risk"
        ),
    )

    print(
        "  parse_error    :",
        item.get(
            "parse_error"
        ),
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)