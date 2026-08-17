from pathlib import Path
import sys
import inspect


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.rts_download as rts_download


print("=" * 120)
print("TEST 18b0 — RUNTIME process_rts_documents")
print("=" * 120)


names = [
    "process_rts_documents",
    "download_related_rts_recursive",
    "download_rts_pdf",
    "_extract_all_links_from_pdf",
    "_parse_celex_links",
]


for name in names:

    print()
    print("=" * 120)
    print("SOURCE :", name)
    print("=" * 120)

    obj = getattr(
        rts_download,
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
        rts_download,
        name,
        None,
    )

    if obj is None:
        continue

    try:
        print(
            name,
            inspect.signature(
                obj
            ),
        )

    except Exception as exc:
        print(
            name,
            "ERROR",
            repr(exc),
        )


print()
print("=" * 120)
print("FIN")
print("=" * 120)