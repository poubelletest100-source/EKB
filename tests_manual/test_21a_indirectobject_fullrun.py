from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import sys

import PyPDF2
from PyPDF2.generic import IndirectObject


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules import rts_download


print("=" * 120)
print("TEST 21a — DIAGNOSTIC COMPLET IndirectObject — RUN GLOBAL")
print("=" * 120)


LOG_PATH = PROJECT_ROOT / "full_run_20260814_output.txt"

RTS_DIR = (
    Path(config.DATA_PATH)
    / config.RTS_PDF_FOLDER
)


print()
print("Log :", LOG_PATH)
print("RTS :", RTS_DIR)

if not LOG_PATH.is_file():
    raise FileNotFoundError(LOG_PATH)

if not RTS_DIR.is_dir():
    raise FileNotFoundError(RTS_DIR)


# =============================================================================
# LISTE EXACTE DES 114 ECHECS
# =============================================================================

log_text = LOG_PATH.read_text(
    encoding="utf-8",
    errors="replace",
)

pattern = re.compile(
    r"\[rts_download\] Échec lecture des liens dans "
    r"(.+?\.pdf) : 'IndirectObject' object is not iterable"
)

failing_names = pattern.findall(
    log_text
)

print()
print("=" * 120)
print("ECHECS EXTRAITS DU LOG")
print("=" * 120)

print(
    "Occurrences log :",
    len(failing_names),
)

print(
    "Fichiers distincts :",
    len(set(failing_names)),
)


# =============================================================================
# HELPERS
# =============================================================================

def dereference(obj):
    if isinstance(
        obj,
        IndirectObject,
    ):
        return obj.get_object()

    return obj


def safe_extract_links(
    filepath: Path,
) -> dict:

    result = {
        "pages": 0,
        "pages_with_annots": 0,
        "annots_raw_indirect": 0,
        "annots_array_after_deref": 0,
        "annotation_objects": 0,
        "action_indirect": 0,
        "uris": set(),
        "errors": [],
    }


    with filepath.open(
        "rb"
    ) as handle:

        reader = PyPDF2.PdfReader(
            handle
        )

        result["pages"] = len(
            reader.pages
        )


        for page_index, page in enumerate(
            reader.pages
        ):

            try:

                page_obj = (
                    page.get_object()
                )

                annots_raw = (
                    page_obj.get(
                        "/Annots"
                    )
                )

                if annots_raw is None:
                    continue


                result[
                    "pages_with_annots"
                ] += 1


                if isinstance(
                    annots_raw,
                    IndirectObject,
                ):
                    result[
                        "annots_raw_indirect"
                    ] += 1


                annots = dereference(
                    annots_raw
                )


                if annots is None:
                    continue


                try:
                    annotations = list(
                        annots
                    )
                except Exception as exc:

                    result["errors"].append(
                        (
                            page_index + 1,
                            "annots_iteration",
                            repr(exc),
                            type(annots).__name__,
                        )
                    )

                    continue


                result[
                    "annots_array_after_deref"
                ] += len(
                    annotations
                )


                for annotation in annotations:

                    try:

                        annotation_obj = (
                            dereference(
                                annotation
                            )
                        )

                        result[
                            "annotation_objects"
                        ] += 1


                        if not hasattr(
                            annotation_obj,
                            "get",
                        ):
                            continue


                        action_raw = (
                            annotation_obj.get(
                                "/A"
                            )
                        )

                        if action_raw is None:
                            continue


                        if isinstance(
                            action_raw,
                            IndirectObject,
                        ):
                            result[
                                "action_indirect"
                            ] += 1


                        action = dereference(
                            action_raw
                        )


                        if not hasattr(
                            action,
                            "get",
                        ):
                            continue


                        uri_raw = action.get(
                            "/URI"
                        )

                        if uri_raw is None:
                            continue


                        uri = dereference(
                            uri_raw
                        )

                        result["uris"].add(
                            str(uri)
                        )


                    except Exception as exc:

                        result["errors"].append(
                            (
                                page_index + 1,
                                "annotation",
                                repr(exc),
                                type(annotation).__name__,
                            )
                        )


            except Exception as exc:

                result["errors"].append(
                    (
                        page_index + 1,
                        "page",
                        repr(exc),
                        type(page).__name__,
                    )
                )


    return result


# =============================================================================
# TEST DES 114 FICHIERS
# =============================================================================

records = []

missing_files = []

runtime_failures = 0
runtime_successes = 0

diagnostic_successes = 0
diagnostic_errors = 0

total_recovered_uris = 0
total_pdf_candidates = 0
total_celex_links = 0

files_with_recovered_uris = 0
files_with_pdf_candidates = 0
files_with_celex = 0

files_with_indirect_annots = 0


for position, filename in enumerate(
    failing_names,
    start=1,
):

    filepath = RTS_DIR / filename


    if not filepath.is_file():

        missing_files.append(
            filename
        )

        continue


    # -------------------------------------------------------------------------
    # CONFIRMATION DU COMPORTEMENT RUNTIME
    # -------------------------------------------------------------------------

    runtime_error = None
    runtime_links = None


    try:

        runtime_links = (
            rts_download
            ._extract_all_links_from_pdf(
                filename,
                RTS_DIR,
            )
        )

        runtime_successes += 1


    except Exception as exc:

        runtime_failures += 1
        runtime_error = repr(
            exc
        )


    # -------------------------------------------------------------------------
    # EXTRACTION DIAGNOSTIQUE AVEC DEREFERENCEMENT
    # -------------------------------------------------------------------------

    try:

        diagnostic = (
            safe_extract_links(
                filepath
            )
        )

        diagnostic_successes += 1


    except Exception as exc:

        diagnostic_errors += 1

        diagnostic = {
            "pages": 0,
            "pages_with_annots": 0,
            "annots_raw_indirect": 0,
            "annots_array_after_deref": 0,
            "annotation_objects": 0,
            "action_indirect": 0,
            "uris": set(),
            "errors": [
                (
                    0,
                    "file",
                    repr(exc),
                    "",
                )
            ],
        }


    uris = diagnostic["uris"]


    if uris:
        files_with_recovered_uris += 1


    total_recovered_uris += len(
        uris
    )


    if diagnostic[
        "annots_raw_indirect"
    ]:

        files_with_indirect_annots += 1


    pdf_candidates = []


    for uri in uris:

        try:

            if (
                rts_download
                ._is_probable_pdf_link(
                    uri
                )
            ):

                pdf_candidates.append(
                    uri
                )

        except Exception:
            pass


    if pdf_candidates:
        files_with_pdf_candidates += 1


    total_pdf_candidates += len(
        pdf_candidates
    )


    try:

        parsed_celex = (
            rts_download
            ._parse_celex_links(
                uris
            )
        )

    except Exception:

        parsed_celex = {}


    if parsed_celex:
        files_with_celex += 1


    total_celex_links += len(
        parsed_celex
    )


    records.append(
        {
            "filename": filename,
            "runtime_error": runtime_error,
            "runtime_link_count": (
                len(runtime_links)
                if runtime_links
                is not None
                else None
            ),
            "pages": diagnostic["pages"],
            "pages_with_annots": (
                diagnostic[
                    "pages_with_annots"
                ]
            ),
            "indirect_annots_pages": (
                diagnostic[
                    "annots_raw_indirect"
                ]
            ),
            "uri_count": len(
                uris
            ),
            "pdf_candidate_count": len(
                pdf_candidates
            ),
            "celex_count": len(
                parsed_celex
            ),
            "diagnostic_error_count": len(
                diagnostic["errors"]
            ),
        }
    )


# =============================================================================
# RESULTATS DETAILLES
# =============================================================================

print()
print("=" * 120)
print("RESULTATS PAR FICHIER")
print("=" * 120)


for record in records:

    print(
        record["filename"],
        "| runtime_error=",
        bool(
            record["runtime_error"]
        ),
        "| pages=",
        record["pages"],
        "| annots_pages=",
        record["pages_with_annots"],
        "| indirect_annots_pages=",
        record["indirect_annots_pages"],
        "| uris=",
        record["uri_count"],
        "| pdf_candidates=",
        record["pdf_candidate_count"],
        "| celex=",
        record["celex_count"],
        "| diagnostic_errors=",
        record["diagnostic_error_count"],
    )


# =============================================================================
# TOP DES BRANCHES POTENTIELLEMENT PERDUES
# =============================================================================

print()
print("=" * 120)
print("TOP PDF AVEC LIENS RECUPERES")
print("=" * 120)


top = sorted(
    records,
    key=lambda item: (
        item["pdf_candidate_count"],
        item["uri_count"],
    ),
    reverse=True,
)[:30]


for record in top:

    print(
        record["filename"],
        "| URI=",
        record["uri_count"],
        "| PDF candidates=",
        record["pdf_candidate_count"],
        "| CELEX=",
        record["celex_count"],
        "| /Annots indirect pages=",
        record["indirect_annots_pages"],
    )


# =============================================================================
# REPARTITION PROFONDEUR
# =============================================================================

depth_counter = Counter()

for filename in failing_names:

    if "_rel_d4_" in filename:
        depth_counter[4] += 1

    elif "_rel_d3_" in filename:
        depth_counter[3] += 1

    elif "_rel_d2_" in filename:
        depth_counter[2] += 1

    else:
        # Les fichiers CELEX directs téléchargés depuis un seed
        # sont eux aussi depth 2 dans le manifest.
        depth_counter[2] += 1


print()
print("=" * 120)
print("REPARTITION APPROXIMATIVE DES ECHECS PAR PROFONDEUR")
print("=" * 120)

for depth in sorted(
    depth_counter
):

    print(
        f"depth {depth} :",
        depth_counter[depth],
    )


# =============================================================================
# SYNTHESE
# =============================================================================

print()
print("=" * 120)
print("SYNTHESE TEST 21a")
print("=" * 120)


print(
    "failing_log_occurrences :",
    len(failing_names),
)

print(
    "failing_unique_files :",
    len(set(failing_names)),
)

print(
    "missing_local_files :",
    len(missing_files),
)

print(
    "runtime_failures_reproduced :",
    runtime_failures,
)

print(
    "runtime_successes_now :",
    runtime_successes,
)

print(
    "diagnostic_safe_extraction_successes :",
    diagnostic_successes,
)

print(
    "diagnostic_safe_extraction_fatal_errors :",
    diagnostic_errors,
)

print(
    "files_with_indirect_annots :",
    files_with_indirect_annots,
)

print(
    "files_with_recovered_uris :",
    files_with_recovered_uris,
)

print(
    "total_recovered_uris :",
    total_recovered_uris,
)

print(
    "files_with_pdf_candidates :",
    files_with_pdf_candidates,
)

print(
    "total_pdf_candidates :",
    total_pdf_candidates,
)

print(
    "files_with_celex :",
    files_with_celex,
)

print(
    "total_celex_links :",
    total_celex_links,
)


if missing_files:

    print()
    print(
        "FICHIERS MANQUANTS :"
    )

    for filename in missing_files:
        print(filename)


print()
print("=" * 120)

if (
    runtime_failures > 0
    and
    files_with_indirect_annots > 0
    and
    diagnostic_successes > 0
):

    print(
        "CONCLUSION PROVISOIRE : "
        "le déréférencement de /Annots récupère au moins une partie "
        "des PDF que le runtime ne sait pas parcourir."
    )

else:

    print(
        "CONCLUSION PROVISOIRE : "
        "la cause nécessite une analyse supplémentaire."
    )

print("=" * 120)
print("FIN")
print("=" * 120)