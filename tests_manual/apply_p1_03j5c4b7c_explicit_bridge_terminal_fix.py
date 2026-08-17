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
    / "legal_addresses.py.bak_p1_03j5c4b7c_bridge_terminal_fix"
)

EXPECTED_SHA256 = (
    "14636292908129dbaf36c09b2b088267e97e0d5461495ad9aff58dd67a666d3d"
)

OLD = '    if not re.search(\n        r"""\n        \\b\n        (?:of|to)\n        \\s+\n        (?:\n            Commission\n            \\s+\n            Implementing\n            \\s+\n        )?\n        $\n        """,\n        normalized,\n        re.IGNORECASE | re.VERBOSE,\n    ):\n        return ""\n'
NEW = '    if not re.search(\n        r"""\n        \\b\n        (?:of|to)\n        (?:\n            \\s+\n            Commission\n            \\s+\n            Implementing\n        )?\n        $\n        """,\n        normalized,\n        re.IGNORECASE | re.VERBOSE,\n    ):\n        return ""\n'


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
            "Refusing P1-03J5C4B7C patch: legal_addresses.py "
            "does not match the exact B7 state."
        )

    source = TARGET.read_text(
        encoding="utf-8"
    )

    old_count = source.count(
        OLD
    )

    new_count = source.count(
        NEW
    )

    print(
        "Old validator anchor count:",
        old_count,
    )
    print(
        "New validator anchor already present:",
        new_count,
    )

    if old_count != 1:
        raise RuntimeError(
            "Expected exactly one old explicit-bridge terminal validator "
            f"anchor; found {old_count}."
        )

    if new_count != 0:
        raise RuntimeError(
            "Refusing patch: corrected validator already appears present."
        )

    shutil.copy2(
        TARGET,
        BACKUP,
    )

    patched = source.replace(
        OLD,
        NEW,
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
        "Change:"
    )
    print(
        "- terminal 'of'/'to' is now valid after bridge normalization/strip;"
    )
    print(
        "- optional 'Commission Implementing' remains supported;"
    )
    print(
        "- closed-vocabulary lexical validation remains unchanged;"
    )
    print(
        "- no CELEX hard-coded; no pipeline/order change; no network."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
