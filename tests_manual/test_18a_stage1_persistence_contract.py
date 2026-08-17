from pathlib import Path
import sys
import inspect
import hashlib


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.rts_download as rts_download


print("=" * 120)
print("TEST 18a — CONTRAT DE PERSISTANCE STAGE 1")
print("=" * 120)


# =============================================================================
# IDENTITE RUNTIME
# =============================================================================

module_path = Path(
    rts_download.__file__
).resolve()


print()
print("=" * 120)
print("MODULE")
print("=" * 120)

print(
    "Fichier :",
    module_path,
)

print(
    "Existe :",
    module_path.exists(),
)


if module_path.exists():

    content = module_path.read_bytes()

    print(
        "Taille :",
        len(content),
    )

    print(
        "SHA256 :",
        hashlib.sha256(
            content
        ).hexdigest(),
    )


# =============================================================================
# CONFIGURATION DES CHEMINS
# =============================================================================

print()
print("=" * 120)
print("CHEMINS CONFIGURES")
print("=" * 120)


for name in [
    "REF_FILE_PATH",
    "RTS_LINKS_FILE",
    "DATA_PATH",
]:

    value = getattr(
        config,
        name,
        "<ABSENT>",
    )

    print(
        name,
        "=",
        repr(value),
    )


print()
print(
    "RTS_LINKS_FILE existe actuellement :",
    config.RTS_LINKS_FILE.is_file(),
)


# =============================================================================
# ATTRIBUTS PERTINENTS
# =============================================================================

print()
print("=" * 120)
print("ATTRIBUTS RTS_DOWNLOAD")
print("=" * 120)


for name in sorted(
    dir(rts_download)
):

    lower = name.lower()

    if (
        "run" in lower
        or "excel" in lower
        or "save" in lower
        or "write" in lower
        or "output" in lower
        or "link" in lower
        or "rts" in lower
        or "download" in lower
    ):

        print(name)


# =============================================================================
# SOURCE run()
# =============================================================================

print()
print("=" * 120)
print("SOURCE rts_download.run")
print("=" * 120)


run_func = getattr(
    rts_download,
    "run",
    None,
)


if run_func is None:

    print("ABSENT")

else:

    try:

        print(
            inspect.getsource(
                run_func
            )
        )

    except Exception as exc:

        print(
            "Impossible :",
            repr(exc),
        )


# =============================================================================
# AUTRES FONCTIONS PERTINENTES
# =============================================================================

candidates = [
    "run",
    "load_reference_excel",
    "download_rts",
    "extract_links",
    "save_links",
    "save_results",
    "write_results",
    "process_links",
]


for name in candidates:

    if name == "run":
        continue

    obj = getattr(
        rts_download,
        name,
        None,
    )

    print()
    print("=" * 120)
    print(
        "SOURCE :",
        name,
    )
    print("=" * 120)

    if obj is None:

        print("ABSENT")
        continue

    try:

        print(
            inspect.getsource(
                obj
            )
        )

    except Exception as exc:

        print(
            "Impossible :",
            repr(exc),
        )


# =============================================================================
# RECHERCHE PHYSIQUE DES ECRITURES EXCEL / CSV
# =============================================================================

print()
print("=" * 120)
print("LIGNES DE PERSISTANCE")
print("=" * 120)


source = module_path.read_text(
    encoding="utf-8",
    errors="replace",
)


keywords = [
    "to_excel",
    "to_csv",
    "ExcelWriter",
    "RTS_LINKS_FILE",
    "RTS_links",
    "output_path",
    "output_file",
    "write_text",
    "write_bytes",
]


for number, line in enumerate(
    source.splitlines(),
    start=1,
):

    lower = line.lower()

    if any(
        keyword.lower() in lower
        for keyword in keywords
    ):

        print(
            f"{number:>5}:",
            line,
        )


# =============================================================================
# REFERENCES A config.RTS_LINKS_FILE
# =============================================================================

print()
print("=" * 120)
print("REFERENCES EXACTES A config.RTS_LINKS_FILE")
print("=" * 120)


count = source.count(
    "RTS_LINKS_FILE"
)


print(
    "Nombre d'occurrences :",
    count,
)


for number, line in enumerate(
    source.splitlines(),
    start=1,
):

    if "RTS_LINKS_FILE" in line:

        print(
            f"{number:>5}:",
            line,
        )


# =============================================================================
# FICHIERS .XLSX ACTUELLEMENT PRESENTS SOUS data
# =============================================================================

print()
print("=" * 120)
print("XLSX ACTUELS SOUS DATA")
print("=" * 120)


data_path = Path(
    config.DATA_PATH
)


xlsx_files = sorted(
    data_path.rglob(
        "*.xlsx"
    )
) if data_path.exists() else []


print(
    "Nombre :",
    len(xlsx_files),
)


for path in xlsx_files:

    try:

        relative = path.relative_to(
            PROJECT_ROOT
        )

    except ValueError:

        relative = path

    print(
        relative
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)