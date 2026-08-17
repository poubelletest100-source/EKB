from __future__ import annotations

from pathlib import Path
import hashlib
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19aa — STAGE2 REEL — TELECHARGEMENT / PERSISTANCE / VALIDITE DISQUE")
print("=" * 120)


DOCUMENTS = [
    {
        "name": "CRR",
        "tuple": ("Regulation", 2013, 575),
    },
    {
        "name": "CRD IV",
        "tuple": ("Directive", 2013, 36),
    },
    {
        "name": "DORA",
        "tuple": ("Regulation", 2022, 2554),
    },
    {
        "name": "EMIR",
        "tuple": ("Regulation", 2012, 648),
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()

    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)

    return h.hexdigest()


def classify_file(path: Path) -> str:
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return "pdf"

    if suffix in {".html", ".htm", ".xhtml"}:
        return "html"

    if suffix == ".xml":
        return "xml"

    if suffix == ".zip":
        return "zip"

    if suffix in {".tif", ".tiff"}:
        return "tif"

    if path.name.lower() == "eli_url.txt":
        return "eli_url"

    return "other"


def validate_pdf(path: Path) -> tuple[bool, str | None]:
    try:
        with path.open("rb") as handle:
            prefix = handle.read(5)

        return prefix == b"%PDF-", None

    except Exception as exc:
        return False, repr(exc)


def validate_html(path: Path) -> tuple[bool, str | None]:
    try:
        data = path.read_bytes()[:8192].lower()

        valid = any(
            marker in data
            for marker in (
                b"<!doctype html",
                b"<html",
                b"<html:",
                b"<?xml",
                b"<xhtml",
            )
        )

        return valid, None

    except Exception as exc:
        return False, repr(exc)


def validate_xml(path: Path) -> tuple[bool, str | None]:
    try:
        ET.parse(path)
        return True, None

    except Exception as exc:
        return False, repr(exc)


def validate_zip(path: Path) -> tuple[bool, str | None]:
    try:
        with zipfile.ZipFile(path) as archive:
            bad = archive.testzip()

        return bad is None, None

    except Exception as exc:
        return False, repr(exc)


global_results = []


with tempfile.TemporaryDirectory(
    prefix="ekb_rpc_test_19aa_"
) as tmp:

    root = Path(tmp)

    print()
    print("RACINE TEMPORAIRE :", root)

    for document in DOCUMENTS:

        print()
        print("=" * 120)
        print(document["name"], "—", document["tuple"])
        print("=" * 120)

        document_root = root / document["name"]

        document_root.mkdir(
            parents=True,
            exist_ok=True,
        )

        external_exception = None
        result = None

        # ---------------------------------------------------------------------
        # EXECUTION REELLE
        # ---------------------------------------------------------------------

        try:

            result = eli_scraper.scrape_from_tuple(
                document["tuple"],
                proxies={},
                output_path=document_root,
            )

        except Exception as exc:

            external_exception = exc

        print()
        print("-" * 120)
        print("RESULTAT scrape_from_tuple")
        print("-" * 120)

        print(
            "Retour :",
            result,
        )

        print(
            "Exception externe :",
            (
                repr(external_exception)
                if external_exception
                else None
            ),
        )

        # ---------------------------------------------------------------------
        # INVENTAIRE DISQUE
        # ---------------------------------------------------------------------

        files = sorted(
            path
            for path in document_root.rglob("*")
            if path.is_file()
        )

        directories = sorted(
            path
            for path in document_root.rglob("*")
            if path.is_dir()
        )

        print()
        print("-" * 120)
        print("ARTEFACTS DISQUE")
        print("-" * 120)

        print(
            "Nombre fichiers :",
            len(files),
        )

        print(
            "Nombre dossiers :",
            len(directories),
        )

        counts = {
            "pdf": 0,
            "html": 0,
            "xml": 0,
            "zip": 0,
            "tif": 0,
            "eli_url": 0,
            "other": 0,
        }

        validations = []

        for index, path in enumerate(
            files,
            start=1,
        ):

            relative = path.relative_to(
                document_root
            )

            kind = classify_file(
                path
            )

            counts[kind] += 1

            size = path.stat().st_size

            digest = sha256_file(
                path
            )

            valid = None
            validation_error = None

            if kind == "pdf":

                valid, validation_error = (
                    validate_pdf(path)
                )

            elif kind == "html":

                valid, validation_error = (
                    validate_html(path)
                )

            elif kind == "xml":

                valid, validation_error = (
                    validate_xml(path)
                )

            elif kind == "zip":

                valid, validation_error = (
                    validate_zip(path)
                )

            print()
            print(f"FICHIER {index}")
            print("Chemin :", relative)
            print("Type :", kind)
            print("Taille :", size)
            print("SHA256 :", digest)

            if valid is not None:

                print(
                    "Valide :",
                    valid,
                )

                print(
                    "Erreur validation :",
                    validation_error,
                )

                validations.append(
                    {
                        "path": str(relative),
                        "kind": kind,
                        "valid": valid,
                    }
                )

            if kind == "eli_url":

                try:
                    print(
                        "Contenu eli_url.txt :",
                        path.read_text(
                            encoding="utf-8"
                        ).strip(),
                    )
                except Exception as exc:
                    print(
                        "Erreur lecture ELI :",
                        repr(exc),
                    )

        # ---------------------------------------------------------------------
        # ASSERTIONS DIAGNOSTIQUES
        # ---------------------------------------------------------------------

        validated_files = [
            item
            for item in validations
        ]

        invalid_files = [
            item
            for item in validations
            if not item["valid"]
        ]

        all_validated_files_ok = (
            len(validated_files) > 0
            and len(invalid_files) == 0
        )

        has_pdf = counts["pdf"] > 0
        has_html = counts["html"] > 0
        has_xml = counts["xml"] > 0
        has_eli = counts["eli_url"] > 0

        semantic_complete = (
            has_pdf
            and has_html
            and has_xml
        )

        bool_matches_complete_success = (
            result is semantic_complete
        )

        print()
        print("-" * 120)
        print("DIAGNOSTIC")
        print("-" * 120)

        print(
            "PDF présent :",
            has_pdf,
        )

        print(
            "HTML présent :",
            has_html,
        )

        print(
            "XML présent :",
            has_xml,
        )

        print(
            "eli_url.txt présent :",
            has_eli,
        )

        print(
            "ZIP restant :",
            counts["zip"] > 0,
        )

        print(
            "TIF extraits :",
            counts["tif"],
        )

        print(
            "Tous fichiers validés corrects :",
            all_validated_files_ok,
        )

        print(
            "Couverture PDF+HTML+XML complète :",
            semantic_complete,
        )

        print(
            "Booléen cohérent avec couverture complète :",
            bool_matches_complete_success,
        )

        print(
            "Exception externe absente :",
            external_exception is None,
        )

        print(
            "Aucun fichier invalide :",
            len(invalid_files) == 0,
        )

        global_results.append(
            {
                "name": document["name"],
                "result": result,
                "exception": (
                    repr(external_exception)
                    if external_exception
                    else None
                ),
                "files": len(files),
                "pdf": counts["pdf"],
                "html": counts["html"],
                "xml": counts["xml"],
                "zip": counts["zip"],
                "tif": counts["tif"],
                "eli_url": counts["eli_url"],
                "invalid": len(invalid_files),
                "semantic_complete": semantic_complete,
                "bool_matches": bool_matches_complete_success,
            }
        )


print()
print("=" * 120)
print("SYNTHESE TEST 19aa")
print("=" * 120)

for item in global_results:

    print()
    print(item["name"])

    print(
        "  retour          :",
        item["result"],
    )

    print(
        "  exception       :",
        item["exception"],
    )

    print(
        "  fichiers        :",
        item["files"],
    )

    print(
        "  pdf             :",
        item["pdf"],
    )

    print(
        "  html            :",
        item["html"],
    )

    print(
        "  xml             :",
        item["xml"],
    )

    print(
        "  zip             :",
        item["zip"],
    )

    print(
        "  tif             :",
        item["tif"],
    )

    print(
        "  eli_url         :",
        item["eli_url"],
    )

    print(
        "  invalides       :",
        item["invalid"],
    )

    print(
        "  complete        :",
        item["semantic_complete"],
    )

    print(
        "  bool_matches    :",
        item["bool_matches"],
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)