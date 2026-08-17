from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]

TARGET = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"

BACKUP = (
    ROOT
    / "modules"
    / "legal_addresses.py.bak_p1_03j5c2_flagfix"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "b1f8a645c0a239bfd92303ddffcbaffaf1da69be376fe9acf0fde4d87e934848"
)

EXPECTED_XML_PARSER_SHA256 = (
    "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f"
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def main() -> int:
    if not TARGET.exists():
        raise FileNotFoundError(TARGET)

    if not XML_PARSER.exists():
        raise FileNotFoundError(XML_PARSER)

    current_hash = digest(TARGET)
    xml_hash = digest(XML_PARSER)

    print(
        "Current legal_addresses.py SHA256:",
        current_hash,
    )
    print(
        "Current xml_parser.py SHA256:",
        xml_hash,
    )

    if current_hash != EXPECTED_LEGAL_ADDRESSES_SHA256:
        raise RuntimeError(
            "Refusing P1-03J5C2 flag fix: legal_addresses.py "
            "does not match the expected post-J5C2 state."
        )

    if xml_hash != EXPECTED_XML_PARSER_SHA256:
        raise RuntimeError(
            "Refusing P1-03J5C2 flag fix: xml_parser.py changed unexpectedly."
        )

    source = TARGET.read_text(
        encoding="utf-8"
    )

    start_marker = "_STRICT_STRUCTURE_RE = re.compile("
    end_marker = "\n\ndef _strict_structure_kind("

    start = source.find(start_marker)
    end = source.find(
        end_marker,
        start,
    )

    if start < 0 or end < 0:
        raise RuntimeError(
            "Could not isolate _STRICT_STRUCTURE_RE block."
        )

    block = source[
        start:end
    ]

    old_flags = "re.IGNORECASE | re.VERBOSE"
    new_flags = "re.VERBOSE"

    count = block.count(old_flags)

    if count != 1:
        raise RuntimeError(
            "Expected exactly one IGNORECASE|VERBOSE flag expression "
            f"inside _STRICT_STRUCTURE_RE; found {count}."
        )

    patched_block = block.replace(
        old_flags,
        new_flags,
        1,
    )

    patched_source = (
        source[:start]
        + patched_block
        + source[end:]
    )

    shutil.copy2(
        TARGET,
        BACKUP,
    )

    TARGET.write_text(
        patched_source,
        encoding="utf-8",
    )

    print("Patched:", TARGET)
    print("Backup:", BACKUP)
    print(
        "New legal_addresses.py SHA256:",
        digest(TARGET),
    )
    print(
        "xml_parser.py unchanged SHA256:",
        digest(XML_PARSER),
    )
    print(
        "P1-03J5C2 flag fix applied: "
        "_STRICT_STRUCTURE_RE now uses re.VERBOSE only."
    )
    print(
        "No extraction or resolution logic changed."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
