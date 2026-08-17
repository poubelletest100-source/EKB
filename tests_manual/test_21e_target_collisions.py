from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import re
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


LOG_PATH = PROJECT_ROOT / "full_run_20260814_output.txt"


print("=" * 120)
print("TEST 21e — COLLISIONS DE CIBLES STAGE 2")
print("=" * 120)


text = LOG_PATH.read_text(
    encoding="utf-8",
    errors="replace",
)


# =============================================================================
# SUCCES `Contenu enregistré`
# =============================================================================

success_pattern = re.compile(
    r"\[eli_scraper\] Contenu enregistr[^\n]*?dans\s*:\s*(.+)"
)

success_paths = [
    value.strip()
    for value in success_pattern.findall(text)
]


targets = [
    Path(value).name
    for value in success_paths
]


counter = Counter(targets)


print()
print("=" * 120)
print("CIBLES DE SUCCÈS")
print("=" * 120)

print(
    "Messages Contenu enregistré :",
    len(targets),
)

print(
    "Cibles distinctes :",
    len(counter),
)


duplicates = {
    target: count
    for target, count in counter.items()
    if count > 1
}


print(
    "Cibles enregistrées plusieurs fois :",
    len(duplicates),
)


for target, count in sorted(
    duplicates.items()
):
    print(
        target,
        "=>",
        count,
    )


# =============================================================================
# WINERROR 32
# =============================================================================

print()
print("=" * 120)
print("WINERROR 32")
print("=" * 120)


winerror_lines = [
    line
    for line in text.splitlines()
    if "WinError 32" in line
]


print(
    "Occurrences :",
    len(winerror_lines),
)


for line in winerror_lines:
    print(line)


# =============================================================================
# TOUTES LES LIGNES AUTOUR DES CIBLES DUPLIQUÉES
# =============================================================================

print()
print("=" * 120)
print("LIGNES DU LOG LIÉES AUX CIBLES DUPLIQUÉES")
print("=" * 120)


for target in sorted(
    duplicates
):

    print()
    print("-" * 120)
    print("TARGET :", target)
    print("-" * 120)

    for line in text.splitlines():

        if target in line:
            print(line)


# =============================================================================
# ELI_URL DES DOSSIERS ACTUELS
# =============================================================================

print()
print("=" * 120)
print("ELI_URL.TXT DES CIBLES")
print("=" * 120)


data_input = PROJECT_ROOT / "data" / "input"


interesting = set(
    duplicates
)

# inclure également toutes les formes base/consolidées
# partageant le même year/number quand possible.
for target in list(
    interesting
):

    match = re.search(
        r"(\d{4}[RLD]\d+)",
        target,
        flags=re.IGNORECASE,
    )

    if not match:
        continue

    core = match.group(1).upper()

    for folder in data_input.iterdir():

        if not folder.is_dir():
            continue

        if core in folder.name.upper():

            interesting.add(
                folder.name
            )


for target in sorted(
    interesting
):

    folder = data_input / target

    print()
    print("TARGET :", target)

    print(
        "exists :",
        folder.is_dir(),
    )

    if not folder.is_dir():
        continue

    eli_file = (
        folder
        / "eli_url.txt"
    )

    print(
        "eli_url exists :",
        eli_file.is_file(),
    )

    if eli_file.is_file():

        print(
            "eli_url :",
            eli_file.read_text(
                encoding="utf-8",
                errors="replace",
            ).strip(),
        )


    for sub in (
        "xml",
        "pdf",
        "html",
        "json",
        "txt",
    ):

        subdir = folder / sub

        if subdir.is_dir():

            files = [
                item
                for item in subdir.rglob("*")
                if item.is_file()
            ]

            print(
                sub,
                "files=",
                len(files),
            )

        else:

            print(
                sub,
                "MISSING_DIR",
            )


# =============================================================================
# PART FILES
# =============================================================================

print()
print("=" * 120)
print("FICHIERS .part RESTANTS")
print("=" * 120)


part_files = list(
    data_input.rglob("*.part")
)


print(
    "Nombre :",
    len(part_files),
)


for path in part_files:
    print(path)


# =============================================================================
# RECHERCHE DES MÊMES FICHIERS DANS PLUSIEURS DOSSIERS
# =============================================================================

print()
print("=" * 120)
print("NOMS DE FICHIERS DUPLIQUÉS ENTRE DOSSIERS")
print("=" * 120)


file_locations = defaultdict(
    list
)


for folder in data_input.iterdir():

    if not folder.is_dir():
        continue

    for path in folder.rglob("*"):

        if not path.is_file():
            continue

        if path.name == "eli_url.txt":
            continue

        file_locations[
            path.name
        ].append(
            path
        )


cross_folder_duplicates = {}


for filename, paths in (
    file_locations.items()
):

    parent_targets = {
        path.relative_to(
            data_input
        ).parts[0]
        for path in paths
    }

    if len(parent_targets) > 1:

        cross_folder_duplicates[
            filename
        ] = paths


print(
    "Noms présents dans plusieurs targets :",
    len(cross_folder_duplicates),
)


for filename, paths in list(
    sorted(
        cross_folder_duplicates.items()
    )
)[:100]:

    print()
    print(filename)

    for path in paths:
        print(
            "  ",
            path,
        )


# =============================================================================
# SYNTHÈSE
# =============================================================================

print()
print("=" * 120)
print("SYNTHÈSE TEST 21e")
print("=" * 120)

print(
    "success_messages :",
    len(targets),
)

print(
    "unique_success_targets :",
    len(counter),
)

print(
    "duplicate_success_targets :",
    len(duplicates),
)

print(
    "winerror32_occurrences :",
    len(winerror_lines),
)

print(
    "remaining_part_files :",
    len(part_files),
)

print(
    "cross_target_duplicate_filenames :",
    len(cross_folder_duplicates),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)