from pathlib import Path
import inspect
import sys

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19q — CONTRAT REEL DE is_in_force_eli")
print("=" * 120)


# =============================================================================
# INTROSPECTION DU RUNTIME
# =============================================================================

print()
print("=" * 120)
print("SIGNATURE")
print("=" * 120)

signature = inspect.signature(
    eli_scraper.is_in_force_eli
)

print(
    signature
)


print()
print("=" * 120)
print("SOURCE RUNTIME")
print("=" * 120)

try:

    source = inspect.getsource(
        eli_scraper.is_in_force_eli
    )

    print(
        source
    )

except Exception as exc:

    print(
        "Source indisponible :",
        repr(exc),
    )


# =============================================================================
# CONSTANTES
# =============================================================================

URL = (
    "https://example.test/resource"
)

IN_FORCE_URI = (
    "http://data.europa.eu/eli/ontology#InForce-inForce"
)

NOT_IN_FORCE_URI = (
    "http://data.europa.eu/eli/ontology#InForce-notInForce"
)


# =============================================================================
# FAKE HTTP
# =============================================================================

class FakeResponse:

    def __init__(
        self,
        *,
        html="",
        status_code=200,
    ):

        self.text = html
        self.content = html.encode(
            "utf-8"
        )

        self.status_code = (
            status_code
        )


    def raise_for_status(self):

        if self.status_code >= 400:

            raise requests.HTTPError(
                f"HTTP {self.status_code} synthetic"
            )


class FakeSession:

    def __init__(
        self,
        response,
    ):

        self.response = response
        self.calls = []


    def get(
        self,
        url,
        *args,
        **kwargs,
    ):

        self.calls.append(
            str(url)
        )

        return self.response


    def close(self):

        pass


# =============================================================================
# HTML HELPERS
# =============================================================================

def html_page(
    *,
    legal_resource=True,
    in_force_resource=None,
):

    tags = []


    if legal_resource:

        tags.append(
            '<meta typeof="eli:LegalResource" '
            'about="https://example.test/resource" />'
        )


    if in_force_resource is not None:

        tags.append(
            '<meta property="eli:in_force" '
            f'resource="{in_force_resource}" />'
        )


    return (
        "<html><head>"
        + "".join(tags)
        + "</head><body></body></html>"
    )


# =============================================================================
# EXECUTION GENERIQUE
# =============================================================================

def execute_case(
    name,
    *,
    html,
    status_code=200,
):

    print()
    print("=" * 120)
    print(name)
    print("=" * 120)


    session = FakeSession(
        FakeResponse(
            html=html,
            status_code=status_code,
        )
    )


    result = None
    error = None


    try:

        kwargs = {
            "proxies": {},
        }


        # Le runtime actuel de find_eli passe déjà session=...
        # mais le test reste robuste si la signature venait à évoluer.
        if (
            "session"
            in signature.parameters
        ):

            kwargs[
                "session"
            ] = session


        result = (
            eli_scraper.is_in_force_eli(
                URL,
                **kwargs,
            )
        )


    except Exception as exc:

        error = exc


    print(
        "Retour :",
        result,
    )


    print(
        "Exception :",
        (
            repr(error)
            if error is not None
            else None
        ),
    )


    print(
        "Type exception :",
        (
            type(error).__name__
            if error is not None
            else None
        ),
    )


    print(
        "Nombre appels HTTP fake :",
        len(
            session.calls
        ),
    )


    return {
        "result": result,
        "error": error,
        "calls": session.calls,
    }


# =============================================================================
# A — STATUT EXPLICITEMENT IN FORCE
# =============================================================================

a = execute_case(
    "A — LegalResource + eli:in_force = InForce-inForce",
    html=html_page(
        legal_resource=True,
        in_force_resource=IN_FORCE_URI,
    ),
)


# =============================================================================
# B — STATUT EXPLICITEMENT NOT IN FORCE
# =============================================================================

b = execute_case(
    "B — LegalResource + eli:in_force != InForce-inForce",
    html=html_page(
        legal_resource=True,
        in_force_resource=NOT_IN_FORCE_URI,
    ),
)


# =============================================================================
# C — STATUT ABSENT
# =============================================================================

c = execute_case(
    "C — LegalResource PRESENTE MAIS eli:in_force ABSENT",
    html=html_page(
        legal_resource=True,
        in_force_resource=None,
    ),
)


# =============================================================================
# D — PAS DE LegalResource
# =============================================================================

d = execute_case(
    "D — PAGE SANS eli:LegalResource",
    html=html_page(
        legal_resource=False,
        in_force_resource=IN_FORCE_URI,
    ),
)


# =============================================================================
# E — ERREUR HTTP
# =============================================================================

e = execute_case(
    "E — HTTP 500",
    html="",
    status_code=500,
)


# =============================================================================
# ANALYSE
# =============================================================================

print()
print("=" * 120)
print("ASSERTIONS DIAGNOSTIQUES")
print("=" * 120)


print(
    "Statut explicite IN_FORCE -> True :",
    a["result"] is True,
)


print(
    "Statut explicite différent -> False :",
    b["result"] is False,
)


print(
    "Statut absent -> True :",
    c["result"] is True,
)


print(
    "Statut absent est distingué de IN_FORCE :",
    (
        c["result"]
        is not a["result"]
    ),
)


print(
    "Page sans LegalResource retourne False :",
    d["result"] is False,
)


print(
    "Page sans LegalResource lève une exception :",
    d["error"] is not None,
)


print(
    "HTTP 500 lève RequestException :",
    isinstance(
        e["error"],
        requests.RequestException,
    ),
)


print()
print("=" * 120)
print("MATRICE")
print("=" * 120)

print(
    "A explicit IN_FORCE :",
    a["result"],
    type(a["error"]).__name__
    if a["error"]
    else None,
)

print(
    "B explicit NOT_IN_FORCE :",
    b["result"],
    type(b["error"]).__name__
    if b["error"]
    else None,
)

print(
    "C status ABSENT :",
    c["result"],
    type(c["error"]).__name__
    if c["error"]
    else None,
)

print(
    "D LegalResource ABSENT :",
    d["result"],
    type(d["error"]).__name__
    if d["error"]
    else None,
)

print(
    "E HTTP ERROR :",
    e["result"],
    type(e["error"]).__name__
    if e["error"]
    else None,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)