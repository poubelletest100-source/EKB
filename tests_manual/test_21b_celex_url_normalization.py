from __future__ import annotations

from pathlib import Path
import inspect
import json
import re
import sys
from urllib.parse import unquote, urlparse, parse_qs

import PyPDF2
from PyPDF2.generic import IndirectObject


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules import rts_download


print("=" * 120)
print("TEST 21b — NORMALISATION URL / CELEX — 3A32015R0233 + 31616A2")
print("=" * 120)


RTS_DIR = Path(config.DATA_PATH) / config.RTS_PDF_FOLDER
MANIFEST_PATH = Path(config.DATA_PATH) / "download_manifest.json"
LOG_PATH = PROJECT_ROOT / "full_run_20260814_output.txt"


# =============================================================================
# HELPERS
# =============================================================================

def dereference(obj):
    if isinstance(obj, IndirectObject):
        return obj.get_object()
    return obj


def extract_raw_uris(filepath: Path) -> list[str]:
    """
    Extraction diagnostique tolérante des URI PDF,
    avec déréférencement des objets PyPDF2.
    """
    uris = []

    with filepath.open("rb") as handle:

        reader = PyPDF2.PdfReader(handle)

        for page in reader.pages:

            page_obj = dereference(page)

            annots = page_obj.get("/Annots")

            if annots is None:
                continue

            annots = dereference(annots)

            try:
                annotations = list(annots)
            except Exception:
                continue

            for annotation in annotations:

                try:
                    annotation = dereference(annotation)

                    if not hasattr(annotation, "get"):
                        continue

                    action = annotation.get("/A")

                    if action is None:
                        continue

                    action = dereference(action)

                    if not hasattr(action, "get"):
                        continue

                    uri = action.get("/URI")

                    if uri is None:
                        continue

                    uri = dereference(uri)

                    uris.append(str(uri))

                except Exception:
                    continue

    return uris


def walk_manifest(nodes, parent=None):
    for node in nodes:

        yield parent, node

        yield from walk_manifest(
            node.get("children", []),
            node,
        )


# =============================================================================
# SOURCE RUNTIME PERTINENTE
# =============================================================================

print()
print("=" * 120)
print("FONCTIONS RUNTIME PERTINENTES")
print("=" * 120)


module_source = inspect.getsource(rts_download)
source_lines = module_source.splitlines()


keywords = (
    "celex",
    "eurlex",
    "quote",
    "unquote",
    "parse",
    "filename",
    "related",
)


for index, line in enumerate(source_lines, start=1):

    low = line.lower()

    if any(keyword in low for keyword in keywords):

        if (
            "def " in line
            or "celex" in low
            or "unquote" in low
        ):

            start = max(0, index - 3)
            end = min(len(source_lines), index + 8)

            print()
            print(f"--- autour ligne {index} ---")

            for i in range(start, end):
                print(
                    f"{i + 1:04d}:",
                    source_lines[i],
                )


# =============================================================================
# MANIFEST
# =============================================================================

print()
print("=" * 120)
print("MANIFEST — RECHERCHE DES CAS")
print("=" * 120)


manifest = json.loads(
    MANIFEST_PATH.read_text(
        encoding="utf-8"
    )
)


manifest_matches = []


for parent, node in walk_manifest(
    manifest.get("documents", [])
):

    filename = str(
        node.get("filename", "")
    )

    source_url = str(
        node.get("source_url", "")
    )

    if (
        "32015R0233" in filename
        or "32015R0233" in source_url
        or "31616A2" in filename
        or "31616a2" in source_url.lower()
    ):

        manifest_matches.append(
            {
                "parent_filename": (
                    parent.get("filename")
                    if parent
                    else None
                ),
                "filename": filename,
                "source_url": source_url,
                "depth": node.get("depth"),
            }
        )


for item in manifest_matches:

    print()
    print(
        "Parent :",
        item["parent_filename"],
    )

    print(
        "Filename :",
        item["filename"],
    )

    print(
        "Depth :",
        item["depth"],
    )

    print(
        "Source URL :",
        item["source_url"],
    )


# =============================================================================
# LOG — URL 3A
# =============================================================================

print()
print("=" * 120)
print("LOG — CAS CELEX:3A32015R0233")
print("=" * 120)


log_text = LOG_PATH.read_text(
    encoding="utf-8",
    errors="replace",
)


for line in log_text.splitlines():

    if (
        "3A32015R0233" in line
        or "32015R0233" in line
    ):

        print(line)


# =============================================================================
# RECHERCHE DANS TOUS LES PDF
# =============================================================================

print()
print("=" * 120)
print("SCAN DES URI BRUTES DES PDF")
print("=" * 120)


raw_matches = []


for filepath in sorted(
    RTS_DIR.glob("*.pdf")
):

    try:
        uris = extract_raw_uris(
            filepath
        )

    except Exception as exc:

        continue


    for uri in uris:

        decoded = unquote(uri)

        if (
            "32015R0233" in uri
            or "32015R0233" in decoded
            or "31616a2" in uri.lower()
            or "31616a2" in decoded.lower()
        ):

            raw_matches.append(
                {
                    "pdf": filepath.name,
                    "raw": uri,
                    "decoded": decoded,
                }
            )


for item in raw_matches:

    print()
    print(
        "PDF SOURCE :",
        item["pdf"],
    )

    print(
        "RAW :",
        item["raw"],
    )

    print(
        "UNQUOTE :",
        item["decoded"],
    )


# =============================================================================
# ANALYSE SPECIFIQUE 32015R0233
# =============================================================================

print()
print("=" * 120)
print("ANALYSE 32015R0233")
print("=" * 120)


target_233 = [
    item
    for item in raw_matches
    if "32015R0233" in item["raw"]
    or "32015R0233" in item["decoded"]
]


print(
    "URI brutes trouvées :",
    len(target_233),
)


for item in target_233:

    print()

    print(
        "PDF :",
        item["pdf"],
    )

    print(
        "raw :",
        item["raw"],
    )

    print(
        "decoded :",
        item["decoded"],
    )


    raw = item["raw"]
    decoded = item["decoded"]


    print(
        "raw contient %3A :",
        "%3A" in raw.upper(),
    )

    print(
        "raw contient CELEX: :",
        "CELEX:" in raw.upper(),
    )

    print(
        "decoded contient CELEX: :",
        "CELEX:" in decoded.upper(),
    )


# =============================================================================
# ANALYSE SPECIFIQUE 31616A2
# =============================================================================

print()
print("=" * 120)
print("ANALYSE 31616A2")
print("=" * 120)


target_31616 = [
    item
    for item in raw_matches
    if "31616a2" in item["raw"].lower()
    or "31616a2" in item["decoded"].lower()
]


print(
    "URI contenant 31616a2 :",
    len(target_31616),
)


for item in target_31616:

    print()

    print(
        "PDF :",
        item["pdf"],
    )

    print(
        "raw :",
        item["raw"],
    )

    print(
        "decoded :",
        item["decoded"],
    )


    # Toutes les chaînes qui ressemblent vaguement à un CELEX
    # dans l'URL brute.
    candidates = re.findall(
        r"[0-9][0-9A-Za-z]{6,15}",
        item["raw"],
    )

    print(
        "candidats alphanumériques :",
        candidates,
    )


# =============================================================================
# TEST DES FONCTIONS CELEX RUNTIME SUR URI BRUTES
# =============================================================================

print()
print("=" * 120)
print("RUNTIME — PARSING DES URI TROUVEES")
print("=" * 120)


for item in raw_matches:

    uri = item["raw"]

    print()
    print(
        "PDF :",
        item["pdf"],
    )

    print(
        "URI :",
        uri,
    )


    # _parse_celex_links prend un iterable d'URL.
    try:

        parsed = (
            rts_download
            ._parse_celex_links(
                [uri]
            )
        )

        print(
            "_parse_celex_links :",
            parsed,
        )

    except Exception as exc:

        print(
            "_parse_celex_links ERROR :",
            repr(exc),
        )


    # Inspecte les helpers disponibles qui contiennent CELEX dans leur nom.
    for name in sorted(
        dir(rts_download)
    ):

        if (
            "celex" not in name.lower()
            or name == "_parse_celex_links"
        ):
            continue

        function = getattr(
            rts_download,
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


        # On n'appelle automatiquement que les helpers
        # prenant exactement un argument requis.
        required = [
            parameter
            for parameter in signature.parameters.values()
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


        try:

            value = function(
                uri
            )

            print(
                f"{name}{signature} =>",
                repr(value),
            )

        except Exception as exc:

            print(
                f"{name}{signature} => ERROR",
                repr(exc),
            )


# =============================================================================
# VERIFICATION SIMPLE DE L'ENCODAGE
# =============================================================================

print()
print("=" * 120)
print("ENCODAGE URL — RAPPEL OBJECTIF")
print("=" * 120)


examples = [
    "CELEX%3A32015R0233",
    "CELEX:32015R0233",
    "CELEX:3A32015R0233",
]


for value in examples:

    print(
        repr(value),
        "-> unquote ->",
        repr(
            unquote(value)
        ),
    )


# =============================================================================
# SYNTHESE
# =============================================================================

print()
print("=" * 120)
print("SYNTHESE TEST 21b")
print("=" * 120)


print(
    "manifest_matches :",
    len(manifest_matches),
)

print(
    "raw_uri_matches :",
    len(raw_matches),
)

print(
    "raw_32015R0233_matches :",
    len(target_233),
)

print(
    "raw_31616a2_matches :",
    len(target_31616),
)


raw_233_has_percent3a = any(
    "%3A" in item["raw"].upper()
    for item in target_233
)


print(
    "32015R0233_raw_contains_percent3A :",
    raw_233_has_percent3a,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)