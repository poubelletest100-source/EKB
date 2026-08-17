from __future__ import annotations

from collections import Counter
from pathlib import Path
from urllib.parse import urlparse
import sys

from bs4 import BeautifulSoup
import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19x — DIAGNOSTIC REEL ELI EUR-LEX — LECTURE SEULE")
print("=" * 120)


# =============================================================================
# DATE FIGEE POUR REPRODUCTIBILITE
# =============================================================================

REFERENCE_DATE = "2026-08-14"


# =============================================================================
# DOCUMENTS REELS
# =============================================================================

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
# HELPERS
# =============================================================================

def is_absolute_http_url(value: str) -> bool:

    parsed = urlparse(
        str(value)
    )

    return (
        parsed.scheme in {"http", "https"}
        and bool(parsed.netloc)
    )


def extract_page_diagnostics(
    text: str,
) -> dict:

    soup = BeautifulSoup(
        text,
        "lxml",
    )

    resources = (
        eli_scraper._legal_resources(
            soup
        )
    )

    in_force_tags = soup.find_all(
        "meta",
        attrs={
            "property": "eli:in_force"
        },
    )

    in_force_values = []

    for tag in in_force_tags:

        value = (
            tag.get("resource")
            or tag.get("content")
            or ""
        )

        in_force_values.append(
            str(value)
        )

    return {
        "legal_resources": resources,
        "in_force_values": in_force_values,
    }


# =============================================================================
# SESSION DE TRACKING
#
# Elle utilise build_session() du runtime pour conserver la vraie
# configuration réseau/retry de EKB_rpc.
# =============================================================================

class TrackingSession:

    def __init__(
        self,
        proxies=None,
    ):

        self.base = (
            eli_scraper.build_session(
                proxies
            )
        )

        self.calls = []


    def get(
        self,
        url,
        *args,
        **kwargs,
    ):

        requested_url = str(
            url
        )

        record = {
            "requested_url": requested_url,
            "status_code": None,
            "final_url": None,
            "content_type": None,
            "legal_resources": [],
            "in_force_values": [],
            "error": None,
        }


        try:

            response = self.base.get(
                url,
                *args,
                **kwargs,
            )

            record[
                "status_code"
            ] = response.status_code

            record[
                "final_url"
            ] = str(
                getattr(
                    response,
                    "url",
                    "",
                )
                or ""
            )

            record[
                "content_type"
            ] = response.headers.get(
                "Content-Type",
                "",
            )


            try:

                diagnostics = (
                    extract_page_diagnostics(
                        response.text
                    )
                )

                record[
                    "legal_resources"
                ] = diagnostics[
                    "legal_resources"
                ]

                record[
                    "in_force_values"
                ] = diagnostics[
                    "in_force_values"
                ]

            except Exception as exc:

                record[
                    "parse_error"
                ] = repr(
                    exc
                )


            self.calls.append(
                record
            )

            return response


        except Exception as exc:

            record[
                "error"
            ] = repr(
                exc
            )

            self.calls.append(
                record
            )

            raise


    def close(self):

        self.base.close()


# =============================================================================
# SAUVEGARDE DU VRAI HELPER
# =============================================================================

original_is_in_force = (
    eli_scraper.is_in_force_eli
)


# =============================================================================
# RESULTATS GLOBAUX
# =============================================================================

global_results = []


# =============================================================================
# EXECUTION
# =============================================================================

for document in DOCUMENTS:

    print()
    print("=" * 120)
    print(
        f"{document['name']} — {document['celex']}"
    )
    print("=" * 120)

    print(
        "Type :",
        document[
            "doc_type"
        ],
    )

    print(
        "Année :",
        document[
            "year"
        ],
    )

    print(
        "Numéro :",
        document[
            "number"
        ],
    )

    print(
        "Date de référence :",
        REFERENCE_DATE,
    )


    session = TrackingSession(
        proxies=None
    )

    status_events = []


    # =========================================================================
    # WRAPPER DU VRAI is_in_force_eli
    #
    # On enregistre exactement ce que find_eli() contrôle,
    # sans changer le résultat fonctionnel.
    # =========================================================================

    def tracking_is_in_force(
        eli_url,
        proxies=None,
        timeout=None,
        session=None,
    ):

        event = {
            "url": str(
                eli_url
            ),
            "result": None,
            "error": None,
        }


        try:

            result = (
                original_is_in_force(
                    eli_url,
                    proxies=proxies,
                    timeout=timeout,
                    session=session,
                )
            )

            event[
                "result"
            ] = result

            status_events.append(
                event
            )

            return result


        except Exception as exc:

            event[
                "error"
            ] = repr(
                exc
            )

            status_events.append(
                event
            )

            raise


    eli_scraper.is_in_force_eli = (
        tracking_is_in_force
    )


    selected = None
    find_error = None


    try:

        selected = (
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


    except Exception as exc:

        find_error = exc


    finally:

        eli_scraper.is_in_force_eli = (
            original_is_in_force
        )


    # =========================================================================
    # IDENTIFICATION DE LA PAGE DE RESOLUTION
    #
    # Le premier GET dont le HTML expose au moins une LegalResource
    # correspond au premier candidat exploitable rencontré par find_eli().
    # =========================================================================

    resolution_call = None

    for call in session.calls:

        if call[
            "legal_resources"
        ]:

            resolution_call = call
            break


    raw_resources = (
        list(
            resolution_call[
                "legal_resources"
            ]
        )
        if resolution_call
        else []
    )


    counter = Counter(
        raw_resources
    )

    duplicates = {
        uri: count
        for uri, count in counter.items()
        if count > 1
    }


    relative_resources = [
        uri
        for uri in raw_resources
        if not is_absolute_http_url(
            uri
        )
    ]


    unique_resources = list(
        dict.fromkeys(
            raw_resources
        )
    )


    # =========================================================================
    # RAISON DE SELECTION OBSERVEE
    # =========================================================================

    true_events = [
        event
        for event in status_events
        if event[
            "result"
        ] is True
    ]


    false_events = [
        event
        for event in status_events
        if event[
            "result"
        ] is False
    ]


    error_events = [
        event
        for event in status_events
        if event[
            "error"
        ] is not None
    ]


    if selected is None:

        selection_reason = (
            "NO_RESOURCE_SELECTED"
        )

    elif (
        len(
            raw_resources
        )
        == 1
        and
        selected
        == raw_resources[0]
        and
        not status_events
    ):

        selection_reason = (
            "SINGLETON_RETURNED_WITHOUT_STATUS_CHECK"
        )

    elif any(
        event[
            "url"
        ]
        == selected
        and
        event[
            "result"
        ] is True
        for event in status_events
    ):

        selection_reason = (
            "STATUS_HELPER_RETURNED_TRUE"
        )

    elif (
        raw_resources
        and
        selected
        == raw_resources[-1]
    ):

        selection_reason = (
            "FALLBACK_RESOURCES_LAST"
        )

    else:

        selection_reason = (
            "OTHER"
        )


    # =========================================================================
    # META ELI:IN_FORCE OBSERVEE POUR LES URLS CONTROLEES
    # =========================================================================

    observed_status_meta = {}


    for event in status_events:

        uri = event[
            "url"
        ]

        matching_calls = [
            call
            for call in session.calls
            if call[
                "requested_url"
            ]
            == uri
        ]

        if matching_calls:

            last = matching_calls[-1]

            observed_status_meta[
                uri
            ] = list(
                last[
                    "in_force_values"
                ]
            )

        else:

            observed_status_meta[
                uri
            ] = []


    # =========================================================================
    # AFFICHAGE — RESULTAT find_eli
    # =========================================================================

    print()
    print("-" * 120)
    print("RESULTAT find_eli")
    print("-" * 120)

    print(
        "Ressource sélectionnée :",
        selected,
    )

    print(
        "Exception find_eli :",
        (
            repr(
                find_error
            )
            if find_error
            else None
        ),
    )

    print(
        "Raison de sélection :",
        selection_reason,
    )


    # =========================================================================
    # PAGE DE RESOLUTION
    # =========================================================================

    print()
    print("-" * 120)
    print("PAGE DE RESOLUTION UTILISEE")
    print("-" * 120)


    if resolution_call:

        print(
            "URL demandée :",
            resolution_call[
                "requested_url"
            ],
        )

        print(
            "URL finale :",
            resolution_call[
                "final_url"
            ],
        )

        print(
            "HTTP :",
            resolution_call[
                "status_code"
            ],
        )

        print(
            "Content-Type :",
            resolution_call[
                "content_type"
            ],
        )

    else:

        print(
            "Aucune page contenant LegalResource détectée."
        )


    # =========================================================================
    # LEGAL RESOURCES
    # =========================================================================

    print()
    print("-" * 120)
    print("LEGAL RESOURCES BRUTES")
    print("-" * 120)

    print(
        "Nombre brut :",
        len(
            raw_resources
        ),
    )

    print(
        "Nombre unique :",
        len(
            unique_resources
        ),
    )

    print(
        "Doublons :",
        duplicates,
    )

    print(
        "Nombre URI relatives :",
        len(
            relative_resources
        ),
    )


    for index, uri in enumerate(
        raw_resources,
        start=1,
    ):

        print(
            f"{index:02d}.",
            uri,
        )

        print(
            "    absolue_http :",
            is_absolute_http_url(
                uri
            ),
        )

        print(
            "    occurrences :",
            counter[
                uri
            ],
        )


    # =========================================================================
    # CONTROLES DE STATUT EFFECTIVEMENT EXECUTES PAR find_eli
    # =========================================================================

    print()
    print("-" * 120)
    print("CONTROLES is_in_force_eli EXECUTES")
    print("-" * 120)

    print(
        "Nombre de contrôles :",
        len(
            status_events
        ),
    )


    if not status_events:

        print(
            "Aucun contrôle de statut exécuté."
        )


    for index, event in enumerate(
        status_events,
        start=1,
    ):

        uri = event[
            "url"
        ]

        print()
        print(
            f"STATUT {index}"
        )

        print(
            "URI :",
            uri,
        )

        print(
            "Retour helper :",
            event[
                "result"
            ],
        )

        print(
            "Erreur :",
            event[
                "error"
            ],
        )

        print(
            "eli:in_force brut observé :",
            observed_status_meta.get(
                uri,
                [],
            ),
        )


        raw_meta = observed_status_meta.get(
            uri,
            [],
        )


        if event[
            "error"
        ] is not None:

            semantic_status = (
                "ERROR"
            )

        elif raw_meta:

            if any(
                str(
                    value
                ).lower().endswith(
                    "inforce-inforce"
                )
                for value in raw_meta
            ):

                semantic_status = (
                    "EXPLICIT_IN_FORCE"
                )

            else:

                semantic_status = (
                    "EXPLICIT_OTHER_STATUS"
                )

        elif event[
            "result"
        ] is True:

            semantic_status = (
                "UNKNOWN_META_ABSENT_BUT_HELPER_TRUE"
            )

        elif event[
            "result"
        ] is False:

            semantic_status = (
                "FALSE_WITHOUT_IN_FORCE_META"
            )

        else:

            semantic_status = (
                "UNKNOWN"
            )


        print(
            "Interprétation diagnostique :",
            semantic_status,
        )


    # =========================================================================
    # APPELS HTTP
    # =========================================================================

    print()
    print("-" * 120)
    print("APPELS HTTP EFFECTUES")
    print("-" * 120)


    for index, call in enumerate(
        session.calls,
        start=1,
    ):

        print()
        print(
            f"HTTP {index}"
        )

        print(
            "Demandée :",
            call[
                "requested_url"
            ],
        )

        print(
            "Finale :",
            call[
                "final_url"
            ],
        )

        print(
            "Status :",
            call[
                "status_code"
            ],
        )

        print(
            "LegalResource count :",
            len(
                call[
                    "legal_resources"
                ]
            ),
        )

        print(
            "eli:in_force :",
            call[
                "in_force_values"
            ],
        )

        print(
            "Erreur :",
            call[
                "error"
            ],
        )


    # =========================================================================
    # ASSERTIONS / DIAGNOSTIC
    # =========================================================================

    print()
    print("-" * 120)
    print("DIAGNOSTIC")
    print("-" * 120)

    print(
        "find_eli a sélectionné une ressource :",
        selected is not None,
    )

    print(
        "LegalResource trouvées :",
        len(
            raw_resources
        )
        > 0,
    )

    print(
        "Doublons réels observés :",
        bool(
            duplicates
        ),
    )

    print(
        "URI relatives réelles observées :",
        bool(
            relative_resources
        ),
    )

    print(
        "Sélection singleton sans contrôle :",
        selection_reason
        == "SINGLETON_RETURNED_WITHOUT_STATUS_CHECK",
    )

    print(
        "Sélection par helper=True :",
        selection_reason
        == "STATUS_HELPER_RETURNED_TRUE",
    )

    print(
        "Sélection par fallback dernière resource :",
        selection_reason
        == "FALLBACK_RESOURCES_LAST",
    )

    print(
        "Au moins un contrôle en erreur :",
        bool(
            error_events
        ),
    )

    print(
        "Au moins un helper=False :",
        bool(
            false_events
        ),
    )

    print(
        "Au moins un helper=True :",
        bool(
            true_events
        ),
    )

    print(
        "Au moins un True avec meta eli:in_force absente :",
        any(
            event[
                "result"
            ] is True
            and
            not observed_status_meta.get(
                event[
                    "url"
                ],
                [],
            )
            for event in status_events
        ),
    )


    global_results.append(
        {
            "name": document[
                "name"
            ],
            "celex": document[
                "celex"
            ],
            "selected": selected,
            "selection_reason": selection_reason,
            "resource_count": len(
                raw_resources
            ),
            "unique_count": len(
                unique_resources
            ),
            "duplicates": duplicates,
            "relative_count": len(
                relative_resources
            ),
            "status_checks": len(
                status_events
            ),
            "status_true": len(
                true_events
            ),
            "status_false": len(
                false_events
            ),
            "status_errors": len(
                error_events
            ),
            "find_error": (
                repr(
                    find_error
                )
                if find_error
                else None
            ),
        }
    )


    session.close()


# =============================================================================
# SYNTHESE
# =============================================================================

print()
print("=" * 120)
print("SYNTHESE TEST 19x")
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
        "  selected       :",
        item[
            "selected"
        ],
    )

    print(
        "  reason         :",
        item[
            "selection_reason"
        ],
    )

    print(
        "  resources      :",
        item[
            "resource_count"
        ],
    )

    print(
        "  uniques        :",
        item[
            "unique_count"
        ],
    )

    print(
        "  duplicates     :",
        item[
            "duplicates"
        ],
    )

    print(
        "  relatives      :",
        item[
            "relative_count"
        ],
    )

    print(
        "  status_checks  :",
        item[
            "status_checks"
        ],
    )

    print(
        "  status_true    :",
        item[
            "status_true"
        ],
    )

    print(
        "  status_false   :",
        item[
            "status_false"
        ],
    )

    print(
        "  status_errors  :",
        item[
            "status_errors"
        ],
    )

    print(
        "  find_error     :",
        item[
            "find_error"
        ],
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)