from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys

from lxml import etree


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config


INPUT_DIR = Path(config.DATA_PATH) / config.INPUTS_FOLDER


print("=" * 120)
print("TEST 21f — INTÉGRITÉ EXHAUSTIVE DES DOSSIERS data/input DU RUN GLOBAL")
print("=" * 120)

print("INPUT_DIR :", INPUT_DIR)


# =============================================================================
# HELPERS
# =============================================================================

def folder_base_identity(name: str) -> str | None:
    """
    32024R3117              -> 32024R3117
    02024R3117-20251229     -> 32024R3117
    """
    value = name.upper().strip()

    match = re.fullmatch(
        r"3(\d{4})([RLD])(\d+)",
        value,
    )

    if match:
        return (
            f"3{int(match.group(1)):04d}"
            f"{match.group(2)}"
            f"{int(match.group(3)):04d}"
        )

    match = re.fullmatch(
        r"0(\d{4})([RLD])(\d+)-(\d{8})",
        value,
    )

    if match:
        return (
            f"3{int(match.group(1)):04d}"
            f"{match.group(2)}"
            f"{int(match.group(3)):04d}"
        )

    return None


def eli_identity(url: str | None) -> str | None:
    if not url:
        return None

    match = re.search(
        r"/eli/(?:reg|reg_del|reg_impl|dir|dir_del|dir_impl|dec)/"
        r"(\d{4})/(\d+)",
        url,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    year = int(match.group(1))
    number = int(match.group(2))

    # Le code R/L/D est inféré du chemin.
    lower = url.lower()

    if "/eli/dir" in lower:
        code = "L"
    elif "/eli/dec" in lower:
        code = "D"
    else:
        code = "R"

    return (
        f"3{year:04d}"
        f"{code}"
        f"{number:04d}"
    )


def files_under(folder: Path, subdir: str) -> list[Path]:
    root = folder / subdir

    if not root.is_dir():
        return []

    return [
        path
        for path in root.rglob("*")
        if path.is_file()
    ]


def total_size(paths: list[Path]) -> int:
    return sum(
        path.stat().st_size
        for path in paths
    )


def valid_pdf(path: Path) -> bool:
    try:
        with path.open("rb") as f:
            return f.read(5) == b"%PDF-"
    except Exception:
        return False


def valid_xml(path: Path) -> bool:
    try:
        etree.parse(str(path))
        return True
    except Exception:
        return False


def valid_json(path: Path):
    try:
        data = json.loads(
            path.read_text(
                encoding="utf-8",
                errors="strict",
            )
        )
        return True, data
    except Exception as exc:
        return False, repr(exc)


# =============================================================================
# INVENTAIRE
# =============================================================================

folders = sorted(
    [
        path
        for path in INPUT_DIR.iterdir()
        if path.is_dir()
    ],
    key=lambda p: p.name,
)


print()
print("=" * 120)
print("INVENTAIRE")
print("=" * 120)

print(
    "Dossiers top-level :",
    len(folders),
)


records = []

total_objects = 0
total_chunks = 0


for folder in folders:

    xml_files = files_under(
        folder,
        "xml",
    )

    pdf_files = files_under(
        folder,
        "pdf",
    )

    html_files = files_under(
        folder,
        "html",
    )

    json_files = files_under(
        folder,
        "json",
    )

    txt_files = files_under(
        folder,
        "txt",
    )


    eli_file = folder / "eli_url.txt"

    eli_url = None

    if eli_file.is_file():
        eli_url = eli_file.read_text(
            encoding="utf-8",
            errors="replace",
        ).strip()


    base_folder = folder_base_identity(
        folder.name
    )

    base_eli = eli_identity(
        eli_url
    )


    # -------------------------------------------------------------------------
    # VALIDITÉ PDF
    # -------------------------------------------------------------------------

    invalid_pdfs = [
        path.name
        for path in pdf_files
        if not valid_pdf(path)
    ]


    # -------------------------------------------------------------------------
    # VALIDITÉ XML
    # -------------------------------------------------------------------------

    invalid_xml = [
        path.name
        for path in xml_files
        if not valid_xml(path)
    ]


    # -------------------------------------------------------------------------
    # JSON
    # -------------------------------------------------------------------------

    json_errors = []

    article_objects = None
    chunk_objects = None


    for path in json_files:

        ok, data = valid_json(
            path
        )

        if not ok:

            json_errors.append(
                (
                    path.name,
                    data,
                )
            )

            continue


        if not isinstance(
            data,
            list,
        ):
            continue


        if path.name.endswith(
            "_chunked.json"
        ):

            chunk_objects = len(data)

        else:

            # Le JSON non chunké produit par Stage3.
            article_objects = len(data)


    if article_objects is not None:
        total_objects += article_objects

    if chunk_objects is not None:
        total_chunks += chunk_objects


    # -------------------------------------------------------------------------
    # ZERO-BYTE
    # -------------------------------------------------------------------------

    all_payload_files = (
        xml_files
        + pdf_files
        + html_files
        + json_files
        + txt_files
    )

    zero_files = [
        str(
            path.relative_to(folder)
        )
        for path in all_payload_files
        if path.stat().st_size == 0
    ]


    # -------------------------------------------------------------------------
    # CLASSIFICATION
    # -------------------------------------------------------------------------

    has_manifestations = (
        len(xml_files) > 0
        and len(pdf_files) > 0
        and len(html_files) > 0
    )

    has_parsed = (
        article_objects is not None
    )

    has_chunked = (
        chunk_objects is not None
    )


    if (
        has_manifestations
        and has_parsed
        and has_chunked
        and not invalid_pdfs
        and not invalid_xml
        and not json_errors
        and not zero_files
    ):
        classification = "COMPLETE_PRESENCE_VALID"

    elif (
        not xml_files
        and not pdf_files
        and not html_files
    ):
        classification = "NO_MANIFESTATIONS"

    elif (
        has_manifestations
        and not has_parsed
    ):
        classification = "MANIFESTATIONS_BUT_NO_PARSED_JSON"

    elif (
        has_parsed
        and not has_chunked
    ):
        classification = "PARSED_BUT_NO_CHUNKS"

    else:
        classification = "PARTIAL_OR_INVALID"


    records.append(
        {
            "folder": folder.name,
            "folder_base": base_folder,
            "eli_url": eli_url,
            "eli_base": base_eli,
            "identity_match": (
                base_folder == base_eli
                if (
                    base_folder
                    and base_eli
                )
                else None
            ),
            "xml_count": len(xml_files),
            "pdf_count": len(pdf_files),
            "html_count": len(html_files),
            "json_count": len(json_files),
            "txt_count": len(txt_files),
            "xml_bytes": total_size(xml_files),
            "pdf_bytes": total_size(pdf_files),
            "html_bytes": total_size(html_files),
            "article_objects": article_objects,
            "chunk_objects": chunk_objects,
            "invalid_pdfs": invalid_pdfs,
            "invalid_xml": invalid_xml,
            "json_errors": json_errors,
            "zero_files": zero_files,
            "classification": classification,
        }
    )


# =============================================================================
# TABLE DÉTAILLÉE
# =============================================================================

print()
print("=" * 120)
print("DÉTAIL PAR DOSSIER")
print("=" * 120)


for item in records:

    print()
    print("-" * 120)

    print(
        item["folder"],
        "| class=",
        item["classification"],
    )

    print(
        "  identity : folder=",
        item["folder_base"],
        "| eli=",
        item["eli_base"],
        "| match=",
        item["identity_match"],
    )

    print(
        "  files : XML=",
        item["xml_count"],
        "PDF=",
        item["pdf_count"],
        "HTML=",
        item["html_count"],
        "JSON=",
        item["json_count"],
        "TXT=",
        item["txt_count"],
    )

    print(
        "  objects=",
        item["article_objects"],
        "| chunks=",
        item["chunk_objects"],
    )

    print(
        "  bytes : XML=",
        item["xml_bytes"],
        "PDF=",
        item["pdf_bytes"],
        "HTML=",
        item["html_bytes"],
    )

    if item["invalid_pdfs"]:
        print(
            "  INVALID PDF :",
            item["invalid_pdfs"],
        )

    if item["invalid_xml"]:
        print(
            "  INVALID XML :",
            item["invalid_xml"],
        )

    if item["json_errors"]:
        print(
            "  JSON ERRORS :",
            item["json_errors"],
        )

    if item["zero_files"]:
        print(
            "  ZERO FILES :",
            item["zero_files"],
        )

    if item["eli_url"]:
        print(
            "  ELI :",
            item["eli_url"],
        )


# =============================================================================
# INCOMPLETS
# =============================================================================

incomplete = [
    item
    for item in records
    if item["classification"]
    != "COMPLETE_PRESENCE_VALID"
]


print()
print("=" * 120)
print("DOSSIERS NON COMPLETS")
print("=" * 120)

print(
    "Nombre :",
    len(incomplete),
)


for item in incomplete:

    print(
        item["folder"],
        "|",
        item["classification"],
        "| XML=",
        item["xml_count"],
        "PDF=",
        item["pdf_count"],
        "HTML=",
        item["html_count"],
        "objects=",
        item["article_objects"],
        "chunks=",
        item["chunk_objects"],
    )


# =============================================================================
# IDENTITÉS INCOHÉRENTES
# =============================================================================

identity_mismatches = [
    item
    for item in records
    if item["identity_match"] is False
]


identity_unknown = [
    item
    for item in records
    if item["identity_match"] is None
]


print()
print("=" * 120)
print("IDENTITÉ DOSSIER vs ELI")
print("=" * 120)

print(
    "Mismatch :",
    len(identity_mismatches),
)

for item in identity_mismatches:

    print(
        item["folder"],
        "| folder_base=",
        item["folder_base"],
        "| eli_base=",
        item["eli_base"],
        "|",
        item["eli_url"],
    )


print(
    "Non vérifiable :",
    len(identity_unknown),
)

for item in identity_unknown:

    print(
        item["folder"],
        "| folder_base=",
        item["folder_base"],
        "| eli_base=",
        item["eli_base"],
        "|",
        item["eli_url"],
    )


# =============================================================================
# PLUSIEURS DOSSIERS POUR LE MÊME ACTE BASE
# =============================================================================

by_base = defaultdict(
    list
)


for item in records:

    if item["folder_base"]:

        by_base[
            item["folder_base"]
        ].append(
            item
        )


multi_version = {
    key: values
    for key, values in by_base.items()
    if len(values) > 1
}


print()
print("=" * 120)
print("PLUSIEURS DOSSIERS POUR LE MÊME ACTE BASE")
print("=" * 120)

print(
    "Nombre d'actes concernés :",
    len(multi_version),
)


for base, values in sorted(
    multi_version.items()
):

    print()
    print(
        base,
    )

    for item in values:

        print(
            "  ",
            item["folder"],
            "|",
            item["classification"],
            "| ELI=",
            item["eli_url"],
        )


# =============================================================================
# FICHIERS .part
# =============================================================================

part_files = list(
    INPUT_DIR.rglob("*.part")
)


print()
print("=" * 120)
print("FICHIERS .part")
print("=" * 120)

print(
    "Nombre :",
    len(part_files),
)

for path in part_files:
    print(path)


# =============================================================================
# SYNTHÈSE
# =============================================================================

classes = Counter(
    item["classification"]
    for item in records
)


print()
print("=" * 120)
print("SYNTHÈSE TEST 21f")
print("=" * 120)

print(
    "folders :",
    len(records),
)

for key, value in sorted(
    classes.items()
):
    print(
        key,
        ":",
        value,
    )

print(
    "incomplete_folders :",
    len(incomplete),
)

print(
    "folder_eli_identity_mismatches :",
    len(identity_mismatches),
)

print(
    "folder_eli_identity_unknown :",
    len(identity_unknown),
)

print(
    "multi_version_base_acts :",
    len(multi_version),
)

print(
    "invalid_pdf_files :",
    sum(
        len(item["invalid_pdfs"])
        for item in records
    ),
)

print(
    "invalid_xml_files :",
    sum(
        len(item["invalid_xml"])
        for item in records
    ),
)

print(
    "json_parse_errors :",
    sum(
        len(item["json_errors"])
        for item in records
    ),
)

print(
    "zero_byte_files :",
    sum(
        len(item["zero_files"])
        for item in records
    ),
)

print(
    "remaining_part_files :",
    len(part_files),
)

print(
    "total_stage3_objects :",
    total_objects,
)

print(
    "total_stage4_chunks :",
    total_chunks,
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)