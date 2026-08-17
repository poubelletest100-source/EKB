from pathlib import Path
import sys
import inspect
import hashlib


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.eli_scraper as eli_scraper


print("=" * 120)
print("TEST 19b0 — CONTRAT RUNTIME STAGE2 ELI")
print("=" * 120)


module_path = Path(
    eli_scraper.__file__
).resolve()


print()
print("=" * 120)
print("MODULE")
print("=" * 120)

print("Fichier :", module_path)
print("Existe :", module_path.exists())


if module_path.exists():

    content = module_path.read_bytes()

    print("Taille :", len(content))
    print(
        "SHA256 :",
        hashlib.sha256(content).hexdigest(),
    )


names = [
    "run",
    "scrape_documents_parallel",
    "scrape_from_tuple",
    "find_eli",
    "scrape_eli_content",
    "_related_documents",
    "_extract_celex_from_eli_page",
]


for name in names:

    print()
    print("=" * 120)
    print("SOURCE :", name)
    print("=" * 120)

    obj = getattr(
        eli_scraper,
        name,
        None,
    )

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


print()
print("=" * 120)
print("SIGNATURES")
print("=" * 120)


for name in names:

    obj = getattr(
        eli_scraper,
        name,
        None,
    )

    if obj is None:
        continue

    try:
        print(
            name,
            inspect.signature(obj),
        )

    except Exception as exc:
        print(
            name,
            "ERROR",
            repr(exc),
        )


print()
print("=" * 120)
print("LIGNES POTENTIELLEMENT LIEES AUX ECHECS")
print("=" * 120)


source = module_path.read_text(
    encoding="utf-8",
    errors="replace",
)


keywords = [
    "return False",
    "return True",
    "except",
    "failed",
    "failure",
    "error",
    "success",
    "results",
    "sum(",
    "raise",
]


for number, line in enumerate(
    source.splitlines(),
    start=1,
):

    if any(
        keyword.lower() in line.lower()
        for keyword in keywords
    ):

        print(
            f"{number:>5}:",
            line,
        )


print()
print("=" * 120)
print("FIN")
print("=" * 120)