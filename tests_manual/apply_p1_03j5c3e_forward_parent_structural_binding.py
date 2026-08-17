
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
    / "legal_addresses.py.bak_p1_03j5c3e_forward_parent"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "804dfbfa05d7f138667b0e30ac86ce6ef2c08fa7533454039c69ba4ac6ca9e6f"
)

EXPECTED_XML_PARSER_SHA256 = (
    "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f"
)

HELPER_BLOCK = '\ndef _strict_forward_parent_connector(\n    connector: str,\n) -> bool:\n    """Recognise omitted-sibling lists governed by a following parent."""\n    value = str(\n        connector or ""\n    ).replace(\n        "\\xa0",\n        " ",\n    )\n\n    if len(value) > 40:\n        return False\n\n    if re.search(\n        r"[.;:!?\\n]",\n        value,\n    ):\n        return False\n\n    return bool(\n        re.fullmatch(\n            r"""\n            \\s*\n            ,\n            \\s*\n            [A-Za-z0-9]+\n            \\s*\n            (?:\n                (?:,|and|or)\n                \\s*\n                [A-Za-z0-9]+\n                \\s*\n            )*\n            \\bof\n            \\s+\n            """,\n            value,\n            re.IGNORECASE | re.VERBOSE,\n        )\n    )\n\n\ndef _strict_forward_parent_resolutions(\n    text: str,\n    records: Sequence[dict],\n    active_paths: Sequence[\n        Tuple[\n            Tuple[str, str],\n            ...,\n        ]\n    ],\n    source_path: Tuple[\n        Tuple[str, str],\n        ...,\n    ],\n    scopes: Sequence[object],\n    *,\n    source_celex: str,\n) -> dict:\n    """Resolve child-before-parent grammar conservatively."""\n    ordered = sorted(\n        records,\n        key=lambda row: (\n            int(\n                row[\n                    "char_start"\n                ]\n            ),\n            int(\n                row[\n                    "char_end"\n                ]\n            ),\n        ),\n    )\n\n    resolutions = {}\n\n    for child, parent in zip(\n        ordered,\n        ordered[1:],\n    ):\n        child_kind = str(\n            child[\n                "kind"\n            ]\n        )\n        parent_kind = str(\n            parent[\n                "kind"\n            ]\n        )\n\n        child_depth = _STRICT_KIND_DEPTH.get(\n            child_kind\n        )\n        parent_depth = _STRICT_KIND_DEPTH.get(\n            parent_kind\n        )\n\n        if (\n            child_depth is None\n            or parent_depth is None\n            or parent_depth >= child_depth\n        ):\n            continue\n\n        connector = text[\n            int(\n                child[\n                    "char_end"\n                ]\n            )\n            :\n            int(\n                parent[\n                    "char_start"\n                ]\n            )\n        ]\n\n        if not _strict_forward_parent_connector(\n            connector\n        ):\n            continue\n\n        pair = [\n            child,\n            parent,\n        ]\n\n        if _strict_segment_in_resolved_external_scope(\n            pair,\n            scopes,\n            source_celex=source_celex,\n        ):\n            continue\n\n        candidates, target_depth = (\n            _strict_candidates_for_segment(\n                pair,\n                active_paths,\n            )\n        )\n\n        selected = _strict_choose_candidate(\n            candidates,\n            source_path,\n            target_depth,\n        )\n\n        if selected is None:\n            continue\n\n        resolutions[\n            (\n                int(\n                    child[\n                        "char_start"\n                    ]\n                ),\n                int(\n                    child[\n                        "char_end"\n                    ]\n                ),\n            )\n        ] = selected\n\n    return resolutions\n\n\n'

OLD_TAIL = '            for row in segment:\n                resolutions[\n                    (\n                        int(\n                            row[\n                                "char_start"\n                            ]\n                        ),\n                        int(\n                            row[\n                                "char_end"\n                            ]\n                        ),\n                    )\n                ] = selected\n\n    for row in records:\n'

NEW_TAIL = '            for row in segment:\n                resolutions[\n                    (\n                        int(\n                            row[\n                                "char_start"\n                            ]\n                        ),\n                        int(\n                            row[\n                                "char_end"\n                            ]\n                        ),\n                    )\n                ] = selected\n\n        # Narrow second pass for child-before-parent grammar with omitted\n        # sibling identifiers, e.g. "Section 3, 4 or 5 of Chapter 6".\n        resolutions.update(\n            _strict_forward_parent_resolutions(\n                text,\n                records,\n                active_paths,\n                source_path,\n                scopes,\n                source_celex=source_celex,\n            )\n        )\n\n    for row in records:\n'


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
            f"{{label}}: expected {{expected_count}} exact anchor(s), "
            f"found {{count}}."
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
            "Refusing P1-03J5C3E patch: legal_addresses.py "
            "does not match the exact post-J5C3B Annex-guard state."
        )

    if xml_hash != EXPECTED_XML_PARSER_SHA256:
        raise RuntimeError(
            "Refusing P1-03J5C3E patch: xml_parser.py changed unexpectedly."
        )

    source = TARGET.read_text(
        encoding="utf-8"
    )

    if (
        "def _strict_forward_parent_resolutions("
        in source
    ):
        raise RuntimeError(
            "Refusing P1-03J5C3E patch: forward-parent resolver "
            "already appears to exist."
        )

    source = replace_exact(
        source,
        "def _strict_structure_candidates(\n",
        HELPER_BLOCK
        + "def _strict_structure_candidates(\n",
        expected_count=1,
        label="forward-parent helper insertion",
    )

    source = replace_exact(
        source,
        OLD_TAIL,
        NEW_TAIL,
        expected_count=1,
        label="forward-parent resolution pass",
    )

    shutil.copy2(
        TARGET,
        BACKUP,
    )

    TARGET.write_text(
        source,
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
        "P1-03J5C3E applied: narrow forward-parent structural binding."
    )
    print(
        "Grammar added: '<child>, <omitted siblings> of <following parent>'."
    )
    print(
        "No Annex, external-act, Article-520 special case, or fail-closed "
        "semantics were added."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
