from __future__ import annotations

from pathlib import Path
import inspect
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.xml_parser as xml_parser


print("=" * 120)
print("TEST 20c0 — INTROSPECTION DES CHEMINS UTILISES PAR xml_parser.run")
print("=" * 120)


print()
print("=" * 120)
print("SOURCE xml_parser.run")
print("=" * 120)

print(
    "Signature :",
    inspect.signature(xml_parser.run),
)

print()
print(
    inspect.getsource(xml_parser.run)
)


print()
print("=" * 120)
print("NOMS GLOBAUX REFERENCÉS PAR run()")
print("=" * 120)

for name in xml_parser.run.__code__.co_names:

    print(
        name,
        "=>",
        repr(
            xml_parser.__dict__.get(
                name,
                "<non présent dans globals xml_parser>",
            )
        ),
    )


print()
print("=" * 120)
print("GLOBALS xml_parser RELATIFS AUX CHEMINS")
print("=" * 120)

keywords = (
    "PATH",
    "DIR",
    "INPUT",
    "DATA",
    "OUTPUT",
    "ROOT",
)

for name, value in sorted(
    xml_parser.__dict__.items()
):

    upper = name.upper()

    if any(
        keyword in upper
        for keyword in keywords
    ):

        if isinstance(
            value,
            (str, Path),
        ):

            print(
                name,
                "=",
                repr(value),
            )


print()
print("=" * 120)
print("CONFIG — ATTRIBUTS RELATIFS AUX CHEMINS")
print("=" * 120)

for name in sorted(
    dir(config)
):

    upper = name.upper()

    if any(
        keyword in upper
        for keyword in keywords
    ):

        try:
            value = getattr(
                config,
                name,
            )
        except Exception as exc:
            value = f"<ERROR {exc!r}>"

        if isinstance(
            value,
            (str, Path),
        ):

            print(
                name,
                "=",
                repr(value),
            )


print()
print("=" * 120)
print("SOURCE DU MODULE AUTOUR DE run()")
print("=" * 120)

module_source = inspect.getsource(
    xml_parser
)

lines = module_source.splitlines()

for index, line in enumerate(
    lines,
    start=1,
):

    if (
        "def run(" in line
        or "DATA_PATH" in line
        or "INPUT_PATH" in line
        or "INPUT_DIR" in line
        or "DATA_DIR" in line
    ):

        start = max(
            0,
            index - 5,
        )

        end = min(
            len(lines),
            index + 10,
        )

        print()
        print(
            f"--- autour ligne {index} ---"
        )

        for position in range(
            start,
            end,
        ):

            print(
                f"{position + 1:04d}:",
                lines[position],
            )


print()
print("=" * 120)
print("FIN")
print("=" * 120)