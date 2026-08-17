from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]

TARGET = (
    ROOT
    / "modules"
    / "legal_addresses.py"
)

BACKUP = (
    ROOT
    / "modules"
    / "legal_addresses.py.bak_p1_03j5c4c4_current_annex_address"
)

EXPECTED_SHA256 = (
    "8ad6822114384a75b8c7af1e0ec6d375fab608424061f25c3f92b7288a0acce7"
)

OLD_BLOCK = '        if selected_path is None:\n            status = UNRESOLVED\n            targets = ()\n        else:\n            status = RESOLVED\n            targets = (\n                _strict_path_address(\n                    selected_path\n                ),\n            )\n'
NEW_BLOCK = '        if selected_path is None:\n            if (\n                str(\n                    row[\n                        "kind"\n                    ]\n                )\n                == "ANNEX"\n                and str(\n                    row[\n                        "identifier"\n                    ]\n                )\n            ):\n                status = RESOLVED\n                targets = (\n                    LegalAddress(\n                        annex=str(\n                            row[\n                                "identifier"\n                            ]\n                        )\n                    ),\n                )\n            else:\n                status = UNRESOLVED\n                targets = ()\n        else:\n            status = RESOLVED\n            targets = (\n                _strict_path_address(\n                    selected_path\n                ),\n            )\n'


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def main() -> int:
    if not TARGET.exists():
        raise FileNotFoundError(
            TARGET
        )

    current_hash = digest(
        TARGET
    )

    print(
        "Current legal_addresses.py SHA256:",
        current_hash,
    )

    if current_hash != EXPECTED_SHA256:
        raise RuntimeError(
            "Refusing P1-03J5C4C4 patch: legal_addresses.py "
            "does not match the exact B8D/C3 GREEN state."
        )

    source = TARGET.read_text(
        encoding="utf-8"
    )

    old_count = source.count(
        OLD_BLOCK
    )
    new_count = source.count(
        NEW_BLOCK
    )

    print(
        "Old Annex resolution anchor count:",
        old_count,
    )
    print(
        "New Annex branch already present:",
        new_count,
    )

    if old_count != 1:
        raise RuntimeError(
            "Expected exactly one strict final-resolution anchor; "
            f"found {old_count}."
        )

    if new_count != 0:
        raise RuntimeError(
            "Refusing patch: Annex address branch already present."
        )

    shutil.copy2(
        TARGET,
        BACKUP,
    )

    patched = source.replace(
        OLD_BLOCK,
        NEW_BLOCK,
        1,
    )

    TARGET.write_text(
        patched,
        encoding="utf-8",
    )

    new_hash = digest(
        TARGET
    )

    print(
        "Patched:",
        TARGET,
    )
    print(
        "Backup:",
        BACKUP,
    )
    print(
        "New legal_addresses.py SHA256:",
        new_hash,
    )
    print()
    print(
        "P1-03J5C4C4 applied."
    )
    print(
        "- Strict ANNEX with no hierarchy path now resolves to "
        "LegalAddress(annex=<canonical identifier>)."
    )
    print(
        "- ANNEX is still NOT added to the active Stage3 hierarchy."
    )
    print(
        "- Existing hierarchy-backed resolution is unchanged."
    )
    print(
        "- Existing strict external phrase bindings run later and may "
        "externalize Annex references proven to belong to another act."
    )
    print(
        "- No CELEX hard-coded; no Stage3 Annex document invented; no network."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
