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
    / "legal_addresses.py.bak_p1_03j5c4b7_strict_external_bindings"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "6c7d15a69cbd9d98e7195183c35b681e38362e9512b5f5e23743df1e1ea257af"
)

EXPECTED_XML_PARSER_SHA256 = (
    "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f"
)

HELPER_BLOCK = '\ndef _strict_external_bridge_to_explicit_act_kind(\n    bridge: str,\n) -> str:\n    """Return a safe strict-structure -> explicit-act bridge kind."""\n    value = str(\n        bridge or ""\n    ).replace(\n        "\\xa0",\n        " ",\n    )\n\n    if len(value) > 100:\n        return ""\n\n    if re.search(\n        r"[.;:!?\\r\\n]",\n        value,\n    ):\n        return ""\n\n    normalized = re.sub(\n        r"\\s+",\n        " ",\n        value,\n    ).strip()\n\n    if not normalized:\n        return ""\n\n    if not re.search(\n        r"""\n        \\b\n        (?:of|to)\n        \\s+\n        (?:\n            Commission\n            \\s+\n            Implementing\n            \\s+\n        )?\n        $\n        """,\n        normalized,\n        re.IGNORECASE | re.VERBOSE,\n    ):\n        return ""\n\n    allowed_words = {\n        "of",\n        "to",\n        "and",\n        "or",\n        "point",\n        "points",\n        "paragraph",\n        "paragraphs",\n        "annex",\n        "part",\n        "title",\n        "chapter",\n        "section",\n        "sections",\n        "subsection",\n        "subsections",\n        "template",\n        "commission",\n        "implementing",\n    }\n\n    for token in re.findall(\n        r"[A-Za-z]+",\n        normalized,\n    ):\n        lowered = token.casefold()\n\n        if lowered in allowed_words:\n            continue\n\n        if len(token) == 1:\n            continue\n\n        if re.fullmatch(\n            r"[IVXLCDM]+",\n            token,\n            re.IGNORECASE,\n        ):\n            continue\n\n        return ""\n\n    direct = normalized.casefold()\n\n    if direct in {\n        "of",\n        "to",\n    }:\n        return "DIRECT"\n\n    if re.search(\n        r"\\b(?:Annex|Part|Title|Chapter|Section|Sections|Subsection|Subsections)\\b",\n        normalized,\n        re.IGNORECASE,\n    ):\n        return "STRUCTURE_CHAIN"\n\n    if re.search(\n        r"\\b(?:point|points|paragraph|paragraphs|Template)\\b",\n        normalized,\n        re.IGNORECASE,\n    ):\n        return "SELECTOR_BRIDGE"\n\n    return "FREE_BRIDGE"\n\n\ndef _strict_external_pronominal_suffix(\n    suffix: str,\n) -> Optional[re.Match[str]]:\n    """Match only proven structural pronoun shapes from the strict corpus."""\n    return re.match(\n        r"""\n        \\s*\n        (?:\n            of\n            \\s+\n            the\n            \\s+\n            Annex\n            \\s+\n            to\n            \\s+\n            that\n            |\n            to\n            \\s+\n            that\n        )\n        \\s+\n        (?P<act_type>Regulation|Directive|Decision)\n        \\b\n        """,\n        str(\n            suffix or ""\n        ).replace(\n            "\\xa0",\n            " ",\n        ),\n        re.IGNORECASE | re.VERBOSE,\n    )\n\n\ndef _strict_external_amendment_bridge_is_safe(\n    bridge: str,\n) -> bool:\n    """Recognise an explicit preceding act introducing an amendment clause."""\n    value = str(\n        bridge or ""\n    ).replace(\n        "\\xa0",\n        " ",\n    )\n\n    if len(value) > 220:\n        return False\n\n    normalized = re.sub(\n        r"\\s+",\n        " ",\n        value,\n    ).strip()\n\n    if not re.search(\n        r"\\bis\\s+amended\\s+as\\s+follows\\s*:",\n        normalized,\n        re.IGNORECASE,\n    ):\n        return False\n\n    return bool(\n        re.search(\n            r"\\b(?:added|inserted|replaced)\\s+in\\s*$",\n            normalized,\n            re.IGNORECASE,\n        )\n    )\n\n\ndef _strict_external_explicit_references(\n    fragment: str,\n    *,\n    effective_source_celex: str,\n    source_article: str,\n):\n    references = (\n        legal_references.extract_reference_occurrences(\n            fragment,\n            source_celex=effective_source_celex,\n            source_article=source_article,\n        )\n    )\n\n    return [\n        occurrence\n        for occurrence in references\n        if not occurrence.is_self_reference\n    ]\n\n\ndef _collect_strict_structure_external_bindings(\n    text: str,\n    *,\n    source_celex: str,\n    source_article: str,\n    scopes: Sequence[_ValidatedLegalScope],\n) -> Tuple[_ExternalPhraseBinding, ...]:\n    """Collect fail-closed external bindings for strict structure references."""\n    canonical_host = _canonical_scope_celex(\n        source_celex\n    )\n\n    bindings: List[_ExternalPhraseBinding] = []\n\n    for strict_match in _STRICT_STRUCTURE_RE.finditer(\n        text\n    ):\n        strict_start = strict_match.start()\n        strict_end = strict_match.end()\n\n        effective_source = (\n            _effective_source_celex_for_span(\n                source_celex=source_celex,\n                scopes=scopes,\n                char_start=strict_start,\n                char_end=strict_end,\n            )\n        )\n\n        if not effective_source:\n            continue\n\n        suffix_end = min(\n            len(text),\n            strict_end + 220,\n        )\n        suffix = text[\n            strict_end:\n            suffix_end\n        ]\n\n        external_after = (\n            _strict_external_explicit_references(\n                suffix,\n                effective_source_celex=effective_source,\n                source_article=source_article,\n            )\n        )\n\n        explicit_binding_added = False\n\n        for reference in sorted(\n            external_after,\n            key=lambda occurrence: (\n                occurrence.char_start,\n                occurrence.char_end,\n            ),\n        ):\n            target_celex = _canonical_scope_celex(\n                reference.target_celex\n            )\n\n            if (\n                not target_celex\n                or target_celex\n                == canonical_host\n            ):\n                continue\n\n            bridge = suffix[\n                :reference.char_start\n            ]\n\n            bridge_kind = (\n                _strict_external_bridge_to_explicit_act_kind(\n                    bridge\n                )\n            )\n\n            if not bridge_kind:\n                continue\n\n            bindings.append(\n                _ExternalPhraseBinding(\n                    char_start=strict_start,\n                    char_end=strict_end,\n                    target_celex=target_celex,\n                    binding_kind=(\n                        "STRICT_STRUCTURE_EXTERNAL_"\n                        + bridge_kind\n                    ),\n                )\n            )\n\n            explicit_binding_added = True\n            break\n\n        if explicit_binding_added:\n            continue\n\n        pronoun_suffix = text[\n            strict_end:\n            min(\n                len(text),\n                strict_end + 120,\n            )\n        ]\n\n        pronoun_match = (\n            _strict_external_pronominal_suffix(\n                pronoun_suffix\n            )\n        )\n\n        if pronoun_match is not None:\n            target_celex = (\n                _resolve_pronominal_external_target(\n                    text,\n                    candidate_start=strict_start,\n                    act_type=pronoun_match.group(\n                        "act_type"\n                    ),\n                    source_article=source_article,\n                    effective_source_celex=effective_source,\n                )\n            )\n\n            target_celex = _canonical_scope_celex(\n                target_celex\n            )\n\n            if (\n                target_celex\n                and target_celex\n                != canonical_host\n            ):\n                bindings.append(\n                    _ExternalPhraseBinding(\n                        char_start=strict_start,\n                        char_end=strict_end,\n                        target_celex=target_celex,\n                        binding_kind=(\n                            "STRICT_STRUCTURE_EXTERNAL_PRONOMINAL"\n                        ),\n                    )\n                )\n                continue\n\n        prefix_start = max(\n            0,\n            strict_start - 260,\n        )\n        prefix = text[\n            prefix_start:\n            strict_start\n        ]\n\n        external_before = (\n            _strict_external_explicit_references(\n                prefix,\n                effective_source_celex=effective_source,\n                source_article=source_article,\n            )\n        )\n\n        for reference in sorted(\n            external_before,\n            key=lambda occurrence: (\n                occurrence.char_end,\n                occurrence.char_start,\n            ),\n            reverse=True,\n        ):\n            target_celex = _canonical_scope_celex(\n                reference.target_celex\n            )\n\n            if (\n                not target_celex\n                or target_celex\n                == canonical_host\n            ):\n                continue\n\n            reference_end = (\n                prefix_start\n                + reference.char_end\n            )\n\n            bridge = text[\n                reference_end:\n                strict_start\n            ]\n\n            if not _strict_external_amendment_bridge_is_safe(\n                bridge\n            ):\n                continue\n\n            bindings.append(\n                _ExternalPhraseBinding(\n                    char_start=strict_start,\n                    char_end=strict_end,\n                    target_celex=target_celex,\n                    binding_kind=(\n                        "STRICT_STRUCTURE_EXTERNAL_AMENDMENT_ANTECEDENT"\n                    ),\n                )\n            )\n            break\n\n    return tuple(\n        bindings\n    )\n\n\n'
OLD_RETURN = '    return tuple(bindings)\n\n\ndef _occurrence_overlaps_span(\n'
NEW_RETURN = '    bindings.extend(\n        _collect_strict_structure_external_bindings(\n            text,\n            source_celex=source_celex,\n            source_article=source_article,\n            scopes=scopes,\n        )\n    )\n\n    return tuple(bindings)\n\n\ndef _occurrence_overlaps_span(\n'
OLD_OVERLAP = '        overlapping_bindings = [\n            binding\n            for binding in bindings\n            if _occurrence_overlaps_span(\n                occurrence,\n                char_start=binding.char_start,\n                char_end=binding.char_end,\n            )\n        ]\n'
NEW_OVERLAP = '        overlapping_bindings = [\n            binding\n            for binding in bindings\n            if (\n                not binding.binding_kind.startswith(\n                    "STRICT_STRUCTURE_EXTERNAL_"\n                )\n                or occurrence.detection_pattern\n                == "strict_structure"\n            )\n            and _occurrence_overlaps_span(\n                occurrence,\n                char_start=binding.char_start,\n                char_end=binding.char_end,\n            )\n        ]\n'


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
            "Refusing P1-03J5C4B7 patch: legal_addresses.py does not "
            "match the frozen post-J5C3 state."
        )

    if (
        xml_hash
        != EXPECTED_XML_PARSER_SHA256
    ):
        raise RuntimeError(
            "Refusing P1-03J5C4B7 patch: xml_parser.py changed unexpectedly."
        )

    source = TARGET.read_text(
        encoding="utf-8"
    )

    if (
        "def _collect_strict_structure_external_bindings("
        in source
    ):
        raise RuntimeError(
            "Refusing P1-03J5C4B7 patch: strict external binding helper "
            "already appears to exist."
        )

    source = replace_exact(
        source,
        "def _collect_external_phrase_bindings(\n",
        HELPER_BLOCK
        + "def _collect_external_phrase_bindings(\n",
        expected_count=1,
        label="strict external helper insertion",
    )

    source = replace_exact(
        source,
        OLD_RETURN,
        NEW_RETURN,
        expected_count=1,
        label="strict external collector hook",
    )

    source = replace_exact(
        source,
        OLD_OVERLAP,
        NEW_OVERLAP,
        expected_count=1,
        label="strict-only external binding gate",
    )

    shutil.copy2(
        TARGET,
        BACKUP,
    )

    TARGET.write_text(
        source,
        encoding="utf-8",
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
        digest(
            TARGET
        ),
    )
    print(
        "xml_parser.py unchanged SHA256:",
        digest(
            XML_PARSER
        ),
    )
    print(
        "P1-03J5C4B7 applied: strict structure external phrase bindings."
    )
    print(
        "New bindings are restricted to detection_pattern='strict_structure'; "
        "legacy occurrences are not eligible for them."
    )
    print(
        "Supported evidence families: explicit safe bridge after, "
        "structural pronoun antecedent, and amendment antecedent."
    )
    print(
        "No CELEX is hard-coded and no network access is used."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
