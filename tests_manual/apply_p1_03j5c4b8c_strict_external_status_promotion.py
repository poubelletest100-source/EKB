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
    / "legal_addresses.py.bak_p1_03j5c4b8c_strict_external_status"
)

EXPECTED_SHA256 = (
    "7c34b0895a7cb79304eb8741dd8cf41ec7ff5a37326edafa99d5d4b28fcdf789"
)

OLD_SIGNATURE = 'def _with_external_target(\n    occurrence: InternalReferenceOccurrence,\n    *,\n    target_celex: str,\n) -> InternalReferenceOccurrence:\n'
NEW_SIGNATURE = 'def _with_external_target(\n    occurrence: InternalReferenceOccurrence,\n    *,\n    target_celex: str,\n    force_externalize: bool = False,\n) -> InternalReferenceOccurrence:\n'
OLD_SHOULD = '    should_externalize = (\n        occurrence.resolution_status == RESOLVED\n    )\n'
NEW_SHOULD = '    should_externalize = (\n        force_externalize\n        or occurrence.resolution_status == RESOLVED\n    )\n'
OLD_CALL = '        if proven_targets:\n            result.append(\n                _with_external_target(\n                    occurrence,\n                    target_celex=next(\n                        iter(\n                            proven_targets\n                        )\n                    ),\n                )\n            )\n            continue\n'
NEW_CALL = '        if proven_targets:\n            strict_external_binding = any(\n                binding.binding_kind.startswith(\n                    "STRICT_STRUCTURE_EXTERNAL_"\n                )\n                for binding in overlapping_bindings\n            )\n\n            result.append(\n                _with_external_target(\n                    occurrence,\n                    target_celex=next(\n                        iter(\n                            proven_targets\n                        )\n                    ),\n                    force_externalize=strict_external_binding,\n                )\n            )\n            continue\n'


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def replace_exact(
    source: str,
    old: str,
    new: str,
    *,
    label: str,
) -> str:
    count = source.count(
        old
    )

    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one anchor, found {count}."
        )

    return source.replace(
        old,
        new,
        1,
    )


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
            "Refusing P1-03J5C4B8C patch: legal_addresses.py "
            "does not match the exact post-B7C state."
        )

    source = TARGET.read_text(
        encoding="utf-8"
    )

    if "force_externalize: bool = False" in source:
        raise RuntimeError(
            "Refusing patch: force_externalize parameter already present."
        )

    source = replace_exact(
        source,
        OLD_SIGNATURE,
        NEW_SIGNATURE,
        label="_with_external_target signature",
    )

    source = replace_exact(
        source,
        OLD_SHOULD,
        NEW_SHOULD,
        label="_with_external_target status decision",
    )

    source = replace_exact(
        source,
        OLD_CALL,
        NEW_CALL,
        label="phrase-binding strict opt-in call",
    )

    shutil.copy2(
        TARGET,
        BACKUP,
    )

    TARGET.write_text(
        source,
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
        "P1-03J5C4B8C applied."
    )
    print(
        "- _with_external_target keeps historical behavior by default."
    )
    print(
        "- force_externalize=True is passed only when an overlapping binding "
        "kind starts with STRICT_STRUCTURE_EXTERNAL_."
    )
    print(
        "- Proven strict external targets become EXTERNAL_ACT even when the "
        "hierarchy resolver had left the occurrence UNRESOLVED."
    )
    print(
        "- Legacy bindings, CELEX resolution, grammar and pipeline order are unchanged."
    )
    print(
        "- No CELEX hard-coded; no network."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
