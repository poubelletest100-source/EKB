from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse
import io
import sys
import zipfile

from bs4 import BeautifulSoup


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19z — VALIDITE REELLE DES MANIFESTATIONS EUR-LEX")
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


def first_bytes_hex(data: bytes, n: int = 16) -> str:
    return data[:n].hex(" ")


def looks_like_pdf(data: bytes) -> bool:
    return data.startswith(b"%PDF-")


def inspect_zip(data: bytes) -> dict:
    result = {
        "pk_signature": data.startswith(b"PK"),
        "zip_valid": False,
        "entries": 0,
        "xml_entries": 0,
        "tif_entries": 0,
        "pdf_entries": 0,
        "html_entries": 0,
        "sample_entries": [],
        "error": None,
    }

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = archive.namelist()

            result["zip_valid"] = archive.testzip() is None
            result["entries"] = len(names)
            result["xml_entries"] = sum(
                name.lower().endswith(".xml")
                for name in names
            )
            result["tif_entries"] = sum(
                name.lower().endswith((".tif", ".tiff"))
                for name in names
            )
            result["pdf_entries"] = sum(
                name.lower().endswith(".pdf")
                for name in names
            )
            result["html_entries"] = sum(
                name.lower().endswith((".html", ".xhtml", ".htm"))
                for name in names
            )
            result["sample_entries"] = names[:15]

    except Exception as exc:
        result["error"] = repr(exc)

    return result


def looks_like_html(data: bytes) -> bool:
    prefix = data[:4096].lower()

    return any(
        marker in prefix
        for marker in (
            b"<!doctype html",
            b"<html",
            b"<html:",
            b"<?xml",
            b"<xhtml",
        )
    )


session = eli_scraper.build_session(
    proxies=None
)

global_results = []


try:

    for document in DOCUMENTS:

        print()
        print("=" * 120)
        print(f"{document['name']} — {document['celex']}")
        print("=" * 120)

        # ---------------------------------------------------------------------
        # 1. Résolution ELI
        # ---------------------------------------------------------------------

        eli_url = eli_scraper.find_eli(
            document["doc_type"],
            document["year"],
            document["number"],
            proxies=None,
            reference_date=REFERENCE_DATE,
            session=session,
        )

        print("ELI sélectionné :", eli_url)

        if not eli_url:
            print("ERREUR : aucun ELI")
            continue

        # ---------------------------------------------------------------------
        # 2. Page ELI
        # ---------------------------------------------------------------------

        eli_response = session.get(
            eli_url,
            timeout=config.REQUEST_TIMEOUT,
        )
        eli_response.raise_for_status()

        eli_soup = BeautifulSoup(
            eli_response.text,
            "lxml",
        )

        resolved_celex = (
            eli_scraper._extract_celex_from_eli_page(
                eli_soup
            )
        )

        print("CELEX résolu :", resolved_celex)

        # ---------------------------------------------------------------------
        # 3. Notice
        # ---------------------------------------------------------------------

        notice_url = (
            f"{config.EURLEX_BASE_URL}"
            f"/legal-content/EN/TXT/XML/"
            f"?uri=CELEX:{resolved_celex}"
        )

        notice_response = session.get(
            notice_url,
            timeout=config.REQUEST_TIMEOUT,
        )
        notice_response.raise_for_status()

        notice_soup = BeautifulSoup(
            notice_response.content,
            "lxml",
        )

        manifestations = (
            eli_scraper._parse_manifestations(
                notice_soup
            )
        )

        print(
            "Manifestation keys :",
            list(manifestations.keys()),
        )

        # ---------------------------------------------------------------------
        # 4. Téléchargement réel de chaque manifestation
        # ---------------------------------------------------------------------

        document_results = []

        for key, urls in manifestations.items():

            logical_format, manifestation_type = key

            for index, url in enumerate(urls, start=1):

                print()
                print("-" * 120)
                print(
                    f"{logical_format.upper()} / "
                    f"{manifestation_type} / "
                    f"item {index}"
                )
                print("-" * 120)

                print("URL :", url)

                result = {
                    "format": logical_format,
                    "manifestation_type": manifestation_type,
                    "url": url,
                    "status": None,
                    "final_url": None,
                    "content_type": None,
                    "size": 0,
                    "valid": False,
                    "error": None,
                }

                try:

                    response = session.get(
                        url,
                        timeout=config.REQUEST_TIMEOUT,
                    )

                    result["status"] = response.status_code
                    result["final_url"] = str(
                        getattr(response, "url", "") or ""
                    )
                    result["content_type"] = (
                        response.headers.get(
                            "Content-Type",
                            "",
                        )
                    )

                    response.raise_for_status()

                    data = response.content

                    result["size"] = len(data)

                    print(
                        "HTTP :",
                        response.status_code,
                    )
                    print(
                        "URL finale :",
                        result["final_url"],
                    )
                    print(
                        "Content-Type :",
                        result["content_type"],
                    )
                    print(
                        "Taille octets :",
                        len(data),
                    )
                    print(
                        "Premiers octets :",
                        first_bytes_hex(data),
                    )

                    # ---------------------------------------------------------
                    # PDF
                    # ---------------------------------------------------------

                    if logical_format == "pdf":

                        valid = looks_like_pdf(data)

                        result["valid"] = valid

                        print(
                            "Signature %PDF- :",
                            valid,
                        )

                    # ---------------------------------------------------------
                    # XML / FMX4 ZIP
                    # ---------------------------------------------------------

                    elif logical_format == "xml":

                        zip_info = inspect_zip(data)

                        result["valid"] = (
                            zip_info["pk_signature"]
                            and zip_info["zip_valid"]
                            and zip_info["xml_entries"] > 0
                        )

                        result["zip_info"] = zip_info

                        print(
                            "Signature PK :",
                            zip_info["pk_signature"],
                        )
                        print(
                            "ZIP valide :",
                            zip_info["zip_valid"],
                        )
                        print(
                            "Entrées :",
                            zip_info["entries"],
                        )
                        print(
                            "XML dans ZIP :",
                            zip_info["xml_entries"],
                        )
                        print(
                            "TIF dans ZIP :",
                            zip_info["tif_entries"],
                        )
                        print(
                            "PDF dans ZIP :",
                            zip_info["pdf_entries"],
                        )
                        print(
                            "HTML dans ZIP :",
                            zip_info["html_entries"],
                        )
                        print(
                            "Exemples entrées :",
                            zip_info["sample_entries"],
                        )
                        print(
                            "Erreur ZIP :",
                            zip_info["error"],
                        )

                    # ---------------------------------------------------------
                    # HTML/XHTML
                    # ---------------------------------------------------------

                    elif logical_format == "html":

                        valid = looks_like_html(data)

                        result["valid"] = valid

                        print(
                            "HTML/XHTML reconnaissable :",
                            valid,
                        )

                    else:

                        print(
                            "Format non validé par ce harnais."
                        )

                except Exception as exc:

                    result["error"] = repr(exc)

                    print(
                        "ERREUR :",
                        repr(exc),
                    )

                print(
                    "VALIDITE FINALE :",
                    result["valid"],
                )

                document_results.append(
                    result
                )

        # ---------------------------------------------------------------------
        # Résumé document
        # ---------------------------------------------------------------------

        successful = [
            item
            for item in document_results
            if item["valid"]
        ]

        invalid = [
            item
            for item in document_results
            if not item["valid"]
        ]

        print()
        print("-" * 120)
        print("RESUME DOCUMENT")
        print("-" * 120)

        print(
            "Manifestations testées :",
            len(document_results),
        )
        print(
            "Manifestations valides :",
            len(successful),
        )
        print(
            "Manifestations invalides :",
            len(invalid),
        )

        print(
            "Tous formats valides :",
            (
                len(document_results) > 0
                and len(invalid) == 0
            ),
        )

        global_results.append(
            {
                "name": document["name"],
                "celex": document["celex"],
                "resolved_celex": resolved_celex,
                "tested": len(document_results),
                "valid": len(successful),
                "invalid": len(invalid),
            }
        )

finally:

    session.close()


print()
print("=" * 120)
print("SYNTHESE TEST 19z")
print("=" * 120)

for item in global_results:

    print()
    print(
        item["name"],
        "-",
        item["celex"],
    )
    print(
        "  resolved_celex :",
        item["resolved_celex"],
    )
    print(
        "  tested         :",
        item["tested"],
    )
    print(
        "  valid          :",
        item["valid"],
    )
    print(
        "  invalid        :",
        item["invalid"],
    )

print()
print("=" * 120)
print("FIN")
print("=" * 120)