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

XML_PARSER = (
    ROOT
    / "modules"
    / "xml_parser.py"
)

BACKUP = (
    ROOT
    / "modules"
    / "legal_addresses.py.bak_p1_03j5c1"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "8cdb0da02c99ce743c67115a33d42a69"
    "dab4a24fa3f13f804d3d36c4036b9a53"
)

EXPECTED_XML_PARSER_SHA256 = (
    "b518da829419b4588ff24e96efe993e9"
    "f3473a965654062163c46847beb1ca6f"
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def replace_exact(
    source: str,
    old: str,
    new: str,
    *,
    expected_count: int,
    label: str,
) -> str:
    count = source.count(
        old
    )

    if count != expected_count:
        raise RuntimeError(
            f"{label}: expected {expected_count} exact anchor(s), "
            f"found {count}."
        )

    return source.replace(
        old,
        new,
    )


def main() -> int:
    if not TARGET.exists():
        raise FileNotFoundError(
            TARGET
        )

    if not XML_PARSER.exists():
        raise FileNotFoundError(
            XML_PARSER
        )

    current_hash = digest(
        TARGET
    )

    xml_hash = digest(
        XML_PARSER
    )

    print(
        "Current legal_addresses.py SHA256:",
        current_hash,
    )
    print(
        "Current xml_parser.py SHA256:",
        xml_hash,
    )

    if (
        current_hash
        != EXPECTED_LEGAL_ADDRESSES_SHA256
    ):
        raise RuntimeError(
            "Refusing P1-03J5C1 patch: legal_addresses.py "
            "does not match the frozen pre-J5 checkpoint."
        )

    if (
        xml_hash
        != EXPECTED_XML_PARSER_SHA256
    ):
        raise RuntimeError(
            "Refusing P1-03J5C1 patch: xml_parser.py "
            "does not match the frozen pre-J5 checkpoint."
        )

    source = TARGET.read_text(
        encoding="utf-8"
    )

    source = replace_exact(
        source,
        '''    section: Optional[str] = None
    annex: Optional[str] = None
''',
        '''    section: Optional[str] = None
    subsection: Optional[str] = None
    annex: Optional[str] = None
''',
        expected_count=1,
        label="LegalAddress subsection field",
    )

    source = replace_exact(
        source,
        '''        for field_name in (
            "part",
            "title",
            "chapter",
            "section",
            "annex",
        ):
''',
        '''        for field_name in (
            "part",
            "title",
            "chapter",
            "section",
            "subsection",
            "annex",
        ):
''',
        expected_count=2,
        label="LegalAddress structural field loops",
    )

    source = replace_exact(
        source,
        '''            "section":
                self.section,

            "annex":
                self.annex,
''',
        '''            "section":
                self.section,

            "subsection":
                self.subsection,

            "annex":
                self.annex,
''',
        expected_count=1,
        label="LegalAddress as_dict subsection",
    )

    source = replace_exact(
        source,
        '''    source_article: str = "",
    legal_scopes: Optional[Sequence[dict]] = None,
) -> List[InternalReferenceOccurrence]:
''',
        '''    source_article: str = "",
    legal_scopes: Optional[Sequence[dict]] = None,
    structure_context: Optional[dict] = None,
) -> List[InternalReferenceOccurrence]:
''',
        expected_count=1,
        label="extract structure_context parameter",
    )

    source = replace_exact(
        source,
        '''    source_article:
        Canonical source Article identifier.  Callers should pass
        ``metadata.Article_number`` rather than infer it from the rendered
        Markdown heading.

    Returns
''',
        '''    source_article:
        Canonical source Article identifier.  Callers should pass
        ``metadata.Article_number`` rather than infer it from the rendered
        Markdown heading.
    structure_context:
        Optional generic hierarchy context reserved for strict-structure
        extraction.  P1-03J5C1 introduces the backward-compatible API only;
        extraction semantics are added in the next transition.

    Returns
''',
        expected_count=1,
        label="extract structure_context docstring",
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
    print(
        "xml_parser.py unchanged SHA256:",
        digest(
            XML_PARSER
        ),
    )
    print(
        "P1-03J5C1 applied: model/API skeleton only."
    )
    print(
        "Strict-structure extraction is intentionally NOT enabled yet."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
