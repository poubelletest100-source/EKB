from pathlib import Path
import sys
import inspect
import hashlib


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.xml_parser as xml_parser
import modules.chunking as chunking


print("=" * 120)
print("TEST 19c0 — CONTRAT DES ENTREES STAGE3 / STAGE4")
print("=" * 120)


modules = [
    ("xml_parser", xml_parser),
    ("chunking", chunking),
]


for label, module in modules:

    print()
    print("=" * 120)
    print(label.upper())
    print("=" * 120)

    module_path = Path(
        module.__file__
    ).resolve()

    print(
        "Fichier :",
        module_path,
    )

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


    print()
    print("-" * 120)
    print("SOURCE run()")
    print("-" * 120)

    run_func = getattr(
        module,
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


    print()
    print("-" * 120)
    print("LIGNES LIEES AUX CHEMINS / SCANS")
    print("-" * 120)

    source = module_path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    keywords = [
        "DATA_PATH",
        "INPUTS_FOLDER",
        "glob(",
        "rglob(",
        "iterdir(",
        ".json",
        ".xml",
        "chunk",
        "folder",
        "directory",
    ]


    for number, line in enumerate(
        source.splitlines(),
        start=1,
    ):

        if any(
            keyword.lower()
            in line.lower()
            for keyword
            in keywords
        ):

            print(
                f"{number:>5}:",
                line,
            )


print()
print("=" * 120)
print("CONFIG")
print("=" * 120)

print(
    "DATA_PATH =",
    config.DATA_PATH,
)

print(
    "INPUTS_FOLDER =",
    config.INPUTS_FOLDER,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)