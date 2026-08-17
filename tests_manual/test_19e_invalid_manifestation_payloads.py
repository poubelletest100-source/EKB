from pathlib import Path
import sys
import tempfile

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19e — PAYLOADS INVALIDES COMPTES COMME SUCCES")
print("=" * 120)


URL_XML = "https://example.test/formex.zip"
URL_PDF = "https://example.test/document.pdf"
URL_HTML = "https://example.test/document.xhtml"


manifestations = {
    ("xml", "fmx4"): [
        URL_XML,
    ],
    ("pdf", "pdfa1a"): [
        URL_PDF,
    ],
    ("html", "xhtml"): [
        URL_HTML,
    ],
}


# =============================================================================
# FAKE RESPONSE
#
# HTTP 200, non vide,
# mais contenu volontairement invalide pour TOUS les formats.
# =============================================================================

class FakeResponse:

    status_code = 200

    headers = {
        "Content-Type": "text/html",
    }

    content = (
        b"<html>"
        b"<body>"
        b"THIS IS NOT A REAL PDF XML ZIP MANIFESTATION"
        b"</body>"
        b"</html>"
    )


    def raise_for_status(self):
        pass


    def iter_content(
        self,
        chunk_size=65536,
    ):

        yield self.content


class FakeSession:

    def __init__(self):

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

        return FakeResponse()


    def close(self):
        pass


# =============================================================================
# EXECUTION REELLE _download_manifestations
# =============================================================================

with tempfile.TemporaryDirectory() as tmp:

    doc_path = Path(tmp) / "32013R0575"

    session = FakeSession()


    stats = (
        eli_scraper._download_manifestations(
            manifestations,
            doc_path,
            proxies={},
            extract_zips=True,
            session=session,
        )
    )


    print()
    print("=" * 120)
    print("STATS")
    print("=" * 120)

    print(
        stats
    )


    # =========================================================================
    # FICHIERS
    # =========================================================================

    files = sorted(
        p
        for p in doc_path.rglob("*")
        if p.is_file()
    )


    print()
    print("=" * 120)
    print("FICHIERS CREES")
    print("=" * 120)


    for path in files:

        print(
            path.relative_to(
                doc_path
            ),
            "| taille =",
            path.stat().st_size,
        )


    # =========================================================================
    # VALIDATION MANUELLE DES PAYLOADS
    # =========================================================================

    pdf_files = list(
        (doc_path / "pdf").glob("*")
    ) if (doc_path / "pdf").exists() else []


    xml_files = list(
        (doc_path / "xml").glob("*")
    ) if (doc_path / "xml").exists() else []


    html_files = list(
        (doc_path / "html").glob("*")
    ) if (doc_path / "html").exists() else []


    pdf_magic_valid = []

    for path in pdf_files:

        pdf_magic_valid.append(
            path.read_bytes().startswith(
                b"%PDF-"
            )
        )


    zip_valid = []

    import zipfile

    for path in xml_files:

        if path.suffix.lower() == ".zip":

            zip_valid.append(
                zipfile.is_zipfile(
                    path
                )
            )


    print()
    print("=" * 120)
    print("VALIDITE REELLE")
    print("=" * 120)

    print(
        "PDF magic valide :",
        pdf_magic_valid,
    )

    print(
        "ZIP valide :",
        zip_valid,
    )


    # =========================================================================
    # CONTENT TYPES
    # =========================================================================

    print()
    print(
        "Content-Type synthétique :",
        FakeResponse.headers[
            "Content-Type"
        ],
    )


    print(
        "Tous les payloads sont en réalité HTML :",
        all(
            path.read_bytes().lstrip().startswith(
                b"<html>"
            )
            for path in files
        ),
    )


    # =========================================================================
    # ASSERTIONS
    # =========================================================================

    print()
    print("=" * 120)
    print("ASSERTIONS DIAGNOSTIQUES")
    print("=" * 120)


    print(
        "XML compté succès :",
        stats.get(
            "xml"
        )
        == 1,
    )

    print(
        "PDF compté succès :",
        stats.get(
            "pdf"
        )
        == 1,
    )

    print(
        "HTML compté succès :",
        stats.get(
            "html"
        )
        == 1,
    )


    print(
        "PDF invalide malgré succès :",
        (
            bool(
                pdf_magic_valid
            )
            and not all(
                pdf_magic_valid
            )
        ),
    )


    print(
        "ZIP FORMEX invalide malgré succès :",
        (
            bool(
                zip_valid
            )
            and not all(
                zip_valid
            )
        ),
    )


    print(
        "Payloads HTML acceptés comme manifestations :",
        all(
            path.read_bytes().lstrip().startswith(
                b"<html>"
            )
            for path in files
        ),
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)