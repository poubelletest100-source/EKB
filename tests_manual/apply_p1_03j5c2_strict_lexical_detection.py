
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]

TARGET = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"
BACKUP = ROOT / "modules" / "legal_addresses.py.bak_p1_03j5c2"

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "ad93fb9b00f7869769f9764ac7e2ea4079fc2597d5643a62cfc63c28dfc8d2da"
)

EXPECTED_XML_PARSER_SHA256 = (
    "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f"
)

STRICT_BLOCK = '\n_STRICT_STRUCTURE_RE = re.compile(\n    r"""\n    \\b\n    (?:\n        Part\n        \\s+\n        (?:\n            One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|\n            [IVXLCDM]+|\\d+\n        )\n        |\n        Title\n        \\s+\n        (?:[IVXLCDM]+|\\d+)\n        |\n        Chapter\n        \\s+\n        \\d+[A-Za-z]?\n        |\n        Section\n        \\s+\n        (?:[A-Z]|\\d+[A-Za-z]?)\n        |\n        Subsection\n        \\s+\n        \\d+[A-Za-z]?\n        |\n        Annex\n        \\s+\n        (?:[IVXLCDM]+|[A-Z]|\\d+[A-Za-z]?)\n    )\n    \\b\n    """,\n    re.IGNORECASE | re.VERBOSE,\n)\n\n\ndef _strict_structure_kind(\n    matched_text: str,\n) -> str:\n    token = str(\n        matched_text or ""\n    ).strip().split(\n        None,\n        1,\n    )[0].upper()\n\n    if token == "SUBSECTION":\n        return "SUBSECTION"\n\n    if token in {\n        "PART",\n        "TITLE",\n        "CHAPTER",\n        "SECTION",\n        "ANNEX",\n    }:\n        return token\n\n    raise ValueError(\n        f"Unsupported strict-structure match: {matched_text!r}"\n    )\n\n\ndef _strict_structure_candidates(\n    text: str,\n    *,\n    source_celex: str,\n    source_article: str,\n) -> Iterable[_Candidate]:\n    for match in _STRICT_STRUCTURE_RE.finditer(\n        text\n    ):\n        kind = _strict_structure_kind(\n            match.group(0)\n        )\n\n        yield _Candidate(\n            occurrence=_occurrence(\n                text=text,\n                match=match,\n                source_celex=source_celex,\n                source_article=source_article,\n                status=UNRESOLVED,\n                targets=(),\n                reference_kind=kind,\n                detection_pattern="strict_structure",\n            ),\n            priority=10,\n        )\n\n\n'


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
    count = source.count(old)

    if count != expected_count:
        raise RuntimeError(
            f"{label}: expected {expected_count} exact anchor(s), "
            f"found {count}."
        )

    return source.replace(
        old,
        new,
        expected_count,
    )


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
            "Refusing P1-03J5C2 patch: legal_addresses.py "
            "does not match the expected post-J5C1 state."
        )

    if xml_hash != EXPECTED_XML_PARSER_SHA256:
        raise RuntimeError(
            "Refusing P1-03J5C2 patch: xml_parser.py changed unexpectedly."
        )

    source = TARGET.read_text(encoding="utf-8")

    if "_STRICT_STRUCTURE_RE = re.compile(" in source:
        raise RuntimeError(
            "Refusing P1-03J5C2 patch: strict-structure implementation "
            "already appears to exist."
        )

    source = replace_exact(
        source,
        "def _occurrence(\n",
        STRICT_BLOCK + "def _occurrence(\n",
        expected_count=1,
        label="strict structure implementation insertion",
    )

    old_anchor = '''        _deictic_candidates(
            source_text,
            source_celex=source_celex,
            source_article=canonical_source_article,
        ),
    )

    for iterator in candidate_iterators:
'''

    new_anchor = '''        _deictic_candidates(
            source_text,
            source_celex=source_celex,
            source_article=canonical_source_article,
        ),
    )

    if structure_context is not None:
        candidate_iterators = (
            candidate_iterators
            + (
                _strict_structure_candidates(
                    source_text,
                    source_celex=source_celex,
                    source_article=canonical_source_article,
                ),
            )
        )

    for iterator in candidate_iterators:
'''

    source = replace_exact(
        source,
        old_anchor,
        new_anchor,
        expected_count=1,
        label="contextual strict candidate activation",
    )

    shutil.copy2(TARGET, BACKUP)
    TARGET.write_text(source, encoding="utf-8")

    print("Patched:", TARGET)
    print("Backup:", BACKUP)
    print("New legal_addresses.py SHA256:", digest(TARGET))
    print("xml_parser.py unchanged SHA256:", digest(XML_PARSER))
    print("P1-03J5C2 applied: strict lexical detection only.")
    print("All strict candidates are intentionally UNRESOLVED.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
