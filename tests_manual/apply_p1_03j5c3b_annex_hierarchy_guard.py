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
    / "legal_addresses.py.bak_p1_03j5c3b_annex_guard"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "0ca74a29df0ef6b546c6ebfa7287bf201736ed849dd422490714ba9ed16537ad"
)

EXPECTED_XML_PARSER_SHA256 = (
    "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def replace_exact(
    source: str,
    old: str,
    new: str,
    *,
    expected_count: int,
    label: str,
) -> str:
    count = source.count(old)

    if count != expected_count:
        raise RuntimeError(
            f"{label}: expected {expected_count} exact anchor(s), found {count}."
        )

    return source.replace(old, new, expected_count)


def main() -> int:
    if not TARGET.exists():
        raise FileNotFoundError(TARGET)

    if not XML_PARSER.exists():
        raise FileNotFoundError(XML_PARSER)

    current_hash = digest(TARGET)
    xml_hash = digest(XML_PARSER)

    print("Current legal_addresses.py SHA256:", current_hash)
    print("Current xml_parser.py SHA256:", xml_hash)

    if current_hash != EXPECTED_LEGAL_ADDRESSES_SHA256:
        raise RuntimeError(
            "Refusing P1-03J5C3B Annex guard: legal_addresses.py "
            "does not match the expected first J5C3B state."
        )

    if xml_hash != EXPECTED_XML_PARSER_SHA256:
        raise RuntimeError(
            "Refusing P1-03J5C3B Annex guard: xml_parser.py changed unexpectedly."
        )

    source = TARGET.read_text(encoding="utf-8")

    old = '''def _strict_candidates_for_segment(
    segment: Sequence[dict],
    active_paths: Sequence[
        Tuple[
            Tuple[str, str],
            ...,
        ]
    ],
) -> Tuple[
    List[
        Tuple[
            Tuple[str, str],
            ...,
        ]
    ],
    int,
]:
    requirements = {
'''

    new = '''def _strict_candidates_for_segment(
    segment: Sequence[dict],
    active_paths: Sequence[
        Tuple[
            Tuple[str, str],
            ...,
        ]
    ],
) -> Tuple[
    List[
        Tuple[
            Tuple[str, str],
            ...,
        ]
    ],
    int,
]:
    kinds = {
        str(
            row[
                "kind"
            ]
        )
        for row in segment
    }

    # ANNEX is a valid strict legal-address family but is deliberately
    # outside the Stage3 active hierarchy universe. J5C3 resolves only
    # hierarchy-backed families; unsupported families fail closed here
    # and are handled by their dedicated later transition.
    if (
        not kinds
        or any(
            kind not in _STRICT_KIND_DEPTH
            for kind in kinds
        )
    ):
        return (
            [],
            0,
        )

    requirements = {
'''

    patched = replace_exact(
        source,
        old,
        new,
        expected_count=1,
        label="_strict_candidates_for_segment hierarchy-family guard",
    )

    shutil.copy2(TARGET, BACKUP)
    TARGET.write_text(patched, encoding="utf-8")

    print("Patched:", TARGET)
    print("Backup:", BACKUP)
    print("New legal_addresses.py SHA256:", digest(TARGET))
    print("xml_parser.py unchanged SHA256:", digest(XML_PARSER))
    print(
        "P1-03J5C3B Annex guard applied: non-hierarchy strict families "
        "now fail closed instead of entering active-path resolution."
    )
    print("No Annex resolution semantics were added.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
