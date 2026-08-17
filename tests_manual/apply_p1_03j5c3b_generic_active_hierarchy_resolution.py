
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
    / "legal_addresses.py.bak_p1_03j5c3b"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "c75e2b0c86d405dc04807e1c3e24432b7da426004bad3bbbd8837821c0275459"
)

EXPECTED_XML_PARSER_SHA256 = (
    "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f"
)

NEW_STRICT_RESOLVER_BLOCK = '_STRICT_KIND_DEPTH = {\n    "PART": 1,\n    "TITLE": 2,\n    "CHAPTER": 3,\n    "SECTION": 4,\n    "SUBSECTION": 5,\n}\n\n_STRICT_PART_WORDS = {\n    "ONE": "1",\n    "TWO": "2",\n    "THREE": "3",\n    "FOUR": "4",\n    "FIVE": "5",\n    "SIX": "6",\n    "SEVEN": "7",\n    "EIGHT": "8",\n    "NINE": "9",\n    "TEN": "10",\n}\n\n\ndef _strict_roman_to_int(\n    value: str,\n) -> Optional[int]:\n    text = str(\n        value or ""\n    ).strip().upper()\n\n    if not re.fullmatch(\n        r"[IVXLCDM]+",\n        text,\n    ):\n        return None\n\n    values = {\n        "I": 1,\n        "V": 5,\n        "X": 10,\n        "L": 50,\n        "C": 100,\n        "D": 500,\n        "M": 1000,\n    }\n\n    total = 0\n    previous = 0\n\n    for char in reversed(\n        text\n    ):\n        current = values[\n            char\n        ]\n\n        if current < previous:\n            total -= current\n        else:\n            total += current\n            previous = current\n\n    return total if total > 0 else None\n\n\ndef _strict_normalize_identifier(\n    kind: str,\n    value: str,\n) -> str:\n    text = str(\n        value or ""\n    ).strip().upper()\n\n    numeric = re.fullmatch(\n        r"0*(\\d+)([A-Z]?)",\n        text,\n    )\n\n    if numeric is not None:\n        return (\n            str(\n                int(\n                    numeric.group(1)\n                )\n            )\n            + numeric.group(2)\n        )\n\n    if kind == "PART":\n        if text in _STRICT_PART_WORDS:\n            return _STRICT_PART_WORDS[\n                text\n            ]\n\n        roman = _strict_roman_to_int(\n            text\n        )\n\n        if roman is not None:\n            return str(\n                roman\n            )\n\n    return text\n\n\ndef _strict_match_identifier(\n    matched_text: str,\n    kind: str,\n) -> str:\n    parts = str(\n        matched_text or ""\n    ).strip().split(\n        None,\n        1,\n    )\n\n    if len(parts) != 2:\n        return ""\n\n    return _strict_normalize_identifier(\n        kind,\n        parts[1],\n    )\n\n\ndef _strict_parse_context_path(\n    value: object,\n) -> Tuple[\n    Tuple[str, str],\n    ...,\n]:\n    text = str(\n        value or ""\n    ).strip()\n\n    if not text:\n        return ()\n\n    result: List[\n        Tuple[str, str]\n    ] = []\n\n    for component in text.split(\n        "/"\n    ):\n        if "=" not in component:\n            return ()\n\n        raw_kind, raw_identifier = (\n            component.split(\n                "=",\n                1,\n            )\n        )\n\n        kind = re.sub(\n            r"[^A-Za-z]",\n            "",\n            raw_kind,\n        ).upper()\n\n        if kind not in _STRICT_KIND_DEPTH:\n            return ()\n\n        identifier = _strict_normalize_identifier(\n            kind,\n            raw_identifier,\n        )\n\n        if not identifier:\n            return ()\n\n        result.append(\n            (\n                kind,\n                identifier,\n            )\n        )\n\n    return tuple(\n        result\n    )\n\n\ndef _strict_context_paths(\n    structure_context: object,\n) -> Tuple[\n    Tuple[\n        Tuple[str, str],\n        ...,\n    ],\n    Tuple[\n        Tuple[\n            Tuple[str, str],\n            ...,\n        ],\n        ...,\n    ],\n]:\n    if not isinstance(\n        structure_context,\n        dict,\n    ):\n        return (\n            (),\n            (),\n        )\n\n    source_path = _strict_parse_context_path(\n        structure_context.get(\n            "source_path",\n            "",\n        )\n    )\n\n    raw_active = structure_context.get(\n        "active_paths",\n        (),\n    )\n\n    if isinstance(\n        raw_active,\n        str,\n    ):\n        raw_active = (\n            raw_active,\n        )\n\n    active_paths: List[\n        Tuple[\n            Tuple[str, str],\n            ...,\n        ]\n    ] = []\n\n    try:\n        iterator = iter(\n            raw_active\n        )\n    except TypeError:\n        iterator = iter(\n            ()\n        )\n\n    for raw_path in iterator:\n        parsed = _strict_parse_context_path(\n            raw_path\n        )\n\n        if parsed:\n            active_paths.append(\n                parsed\n            )\n\n    return (\n        source_path,\n        tuple(\n            sorted(\n                set(\n                    active_paths\n                )\n            )\n        ),\n    )\n\n\ndef _strict_connector_allows_chain(\n    connector: str,\n) -> bool:\n    value = str(\n        connector or ""\n    ).replace(\n        "\\xa0",\n        " ",\n    )\n\n    if len(value) > 40:\n        return False\n\n    if re.search(\n        r"\\b(?:and|or)\\b",\n        value,\n        re.IGNORECASE,\n    ):\n        return False\n\n    if re.search(\n        r"[.;:!?]",\n        value,\n    ):\n        return False\n\n    if re.search(\n        r"\\n\\s*\\n",\n        value,\n    ):\n        return False\n\n    return bool(\n        re.fullmatch(\n            r"\\s*(?:,\\s*)?(?:of\\s+)?\\s*",\n            value,\n            re.IGNORECASE,\n        )\n    )\n\n\ndef _strict_segments(\n    text: str,\n    records: Sequence[dict],\n) -> List[\n    List[dict]\n]:\n    if not records:\n        return []\n\n    ordered = sorted(\n        records,\n        key=lambda row: (\n            int(\n                row[\n                    "char_start"\n                ]\n            ),\n            int(\n                row[\n                    "char_end"\n                ]\n            ),\n        ),\n    )\n\n    segments: List[\n        List[dict]\n    ] = []\n\n    current = [\n        ordered[0]\n    ]\n\n    direction: Optional[\n        int\n    ] = None\n\n    for row in ordered[1:]:\n        previous = current[-1]\n\n        connector = text[\n            int(\n                previous[\n                    "char_end"\n                ]\n            )\n            :\n            int(\n                row[\n                    "char_start"\n                ]\n            )\n        ]\n\n        if not _strict_connector_allows_chain(\n            connector\n        ):\n            segments.append(\n                current\n            )\n            current = [\n                row\n            ]\n            direction = None\n            continue\n\n        previous_depth = _STRICT_KIND_DEPTH.get(\n            str(\n                previous[\n                    "kind"\n                ]\n            )\n        )\n\n        current_depth = _STRICT_KIND_DEPTH.get(\n            str(\n                row[\n                    "kind"\n                ]\n            )\n        )\n\n        if (\n            previous_depth is None\n            or current_depth is None\n        ):\n            segments.append(\n                current\n            )\n            current = [\n                row\n            ]\n            direction = None\n            continue\n\n        delta = (\n            current_depth\n            - previous_depth\n        )\n\n        if delta == 0:\n            segments.append(\n                current\n            )\n            current = [\n                row\n            ]\n            direction = None\n            continue\n\n        sign = 1 if delta > 0 else -1\n\n        if direction is None:\n            current.append(\n                row\n            )\n            direction = sign\n            continue\n\n        if sign != direction:\n            segments.append(\n                current\n            )\n            current = [\n                row\n            ]\n            direction = None\n            continue\n\n        current.append(\n            row\n        )\n\n    if current:\n        segments.append(\n            current\n        )\n\n    return segments\n\n\ndef _strict_common_ancestor_score(\n    candidate: Tuple[\n        Tuple[str, str],\n        ...,\n    ],\n    source_path: Tuple[\n        Tuple[str, str],\n        ...,\n    ],\n    target_depth: int,\n) -> int:\n    source_by_kind = {\n        kind: identifier\n        for kind, identifier\n        in source_path\n        if _STRICT_KIND_DEPTH.get(\n            kind,\n            999,\n        )\n        < target_depth\n    }\n\n    score = 0\n\n    for kind, identifier in candidate:\n        if _STRICT_KIND_DEPTH.get(\n            kind,\n            999,\n        ) >= target_depth:\n            continue\n\n        if source_by_kind.get(\n            kind\n        ) == identifier:\n            score += 1\n\n    return score\n\n\ndef _strict_choose_candidate(\n    candidates: Sequence[\n        Tuple[\n            Tuple[str, str],\n            ...,\n        ]\n    ],\n    source_path: Tuple[\n        Tuple[str, str],\n        ...,\n    ],\n    target_depth: int,\n) -> Optional[\n    Tuple[\n        Tuple[str, str],\n        ...,\n    ]\n]:\n    candidate_list = sorted(\n        set(\n            candidates\n        )\n    )\n\n    if not candidate_list:\n        return None\n\n    if len(candidate_list) == 1:\n        return candidate_list[\n            0\n        ]\n\n    scored = [\n        (\n            _strict_common_ancestor_score(\n                candidate,\n                source_path,\n                target_depth,\n            ),\n            candidate,\n        )\n        for candidate\n        in candidate_list\n    ]\n\n    maximum = max(\n        score\n        for score, _\n        in scored\n    )\n\n    best = [\n        candidate\n        for score, candidate\n        in scored\n        if score == maximum\n    ]\n\n    if (\n        maximum > 0\n        and len(best) == 1\n    ):\n        return best[\n            0\n        ]\n\n    return None\n\n\ndef _strict_candidates_for_segment(\n    segment: Sequence[dict],\n    active_paths: Sequence[\n        Tuple[\n            Tuple[str, str],\n            ...,\n        ]\n    ],\n) -> Tuple[\n    List[\n        Tuple[\n            Tuple[str, str],\n            ...,\n        ]\n    ],\n    int,\n]:\n    requirements = {\n        (\n            str(\n                row[\n                    "kind"\n                ]\n            ),\n            str(\n                row[\n                    "identifier"\n                ]\n            ),\n        )\n        for row in segment\n    }\n\n    target_depth = max(\n        _STRICT_KIND_DEPTH[\n            kind\n        ]\n        for kind, _\n        in requirements\n    )\n\n    candidates: List[\n        Tuple[\n            Tuple[str, str],\n            ...,\n        ]\n    ] = []\n\n    for path in active_paths:\n        if not path:\n            continue\n\n        last_kind = path[\n            -1\n        ][0]\n\n        if _STRICT_KIND_DEPTH.get(\n            last_kind\n        ) != target_depth:\n            continue\n\n        if requirements.issubset(\n            set(\n                path\n            )\n        ):\n            candidates.append(\n                path\n            )\n\n    return (\n        candidates,\n        target_depth,\n    )\n\n\ndef _strict_path_address(\n    path: Sequence[\n        Tuple[str, str]\n    ],\n) -> LegalAddress:\n    values = {\n        kind.casefold():\n            identifier\n        for kind, identifier\n        in path\n    }\n\n    return LegalAddress(\n        part=values.get(\n            "part"\n        ),\n        title=values.get(\n            "title"\n        ),\n        chapter=values.get(\n            "chapter"\n        ),\n        section=values.get(\n            "section"\n        ),\n        subsection=values.get(\n            "subsection"\n        ),\n    )\n\n\ndef _strict_segment_in_resolved_external_scope(\n    segment: Sequence[dict],\n    scopes: Sequence[object],\n    *,\n    source_celex: str,\n) -> bool:\n    canonical_source = re.sub(\n        r"\\s+",\n        "",\n        str(\n            source_celex or ""\n        ),\n    ).upper()\n\n    if not canonical_source:\n        return False\n\n    for row in segment:\n        start = int(\n            row[\n                "char_start"\n            ]\n        )\n        end = int(\n            row[\n                "char_end"\n            ]\n        )\n\n        for scope in scopes:\n            scope_start = int(\n                getattr(\n                    scope,\n                    "char_start",\n                    -1,\n                )\n            )\n            scope_end = int(\n                getattr(\n                    scope,\n                    "char_end",\n                    -1,\n                )\n            )\n\n            if not (\n                scope_start\n                <= start\n                and end\n                <= scope_end\n            ):\n                continue\n\n            status = str(\n                getattr(\n                    scope,\n                    "resolution_status",\n                    "",\n                )\n            ).upper()\n\n            target = re.sub(\n                r"\\s+",\n                "",\n                str(\n                    getattr(\n                        scope,\n                        "target_celex",\n                        "",\n                    )\n                    or ""\n                ),\n            ).upper()\n\n            if (\n                status == RESOLVED\n                and target\n                and target\n                != canonical_source\n            ):\n                return True\n\n    return False\n\n\ndef _strict_structure_candidates(\n    text: str,\n    *,\n    source_celex: str,\n    source_article: str,\n    structure_context: object,\n    scopes: Sequence[object],\n) -> Iterable[_Candidate]:\n    """Yield strict structural references with generic hierarchy resolution."""\n    source_path, active_paths = (\n        _strict_context_paths(\n            structure_context\n        )\n    )\n\n    matches = list(\n        _STRICT_STRUCTURE_RE.finditer(\n            text\n        )\n    )\n\n    records: List[\n        dict\n    ] = []\n\n    for match in matches:\n        kind = _strict_structure_kind(\n            match.group(0)\n        )\n\n        records.append(\n            {\n                "match":\n                    match,\n                "kind":\n                    kind,\n                "identifier":\n                    _strict_match_identifier(\n                        match.group(0),\n                        kind,\n                    ),\n                "char_start":\n                    match.start(),\n                "char_end":\n                    match.end(),\n            }\n        )\n\n    resolutions = {}\n\n    if active_paths:\n        for segment in _strict_segments(\n            text,\n            records,\n        ):\n            if _strict_segment_in_resolved_external_scope(\n                segment,\n                scopes,\n                source_celex=source_celex,\n            ):\n                continue\n\n            candidates, target_depth = (\n                _strict_candidates_for_segment(\n                    segment,\n                    active_paths,\n                )\n            )\n\n            selected = _strict_choose_candidate(\n                candidates,\n                source_path,\n                target_depth,\n            )\n\n            if selected is None:\n                continue\n\n            for row in segment:\n                resolutions[\n                    (\n                        int(\n                            row[\n                                "char_start"\n                            ]\n                        ),\n                        int(\n                            row[\n                                "char_end"\n                            ]\n                        ),\n                    )\n                ] = selected\n\n    for row in records:\n        match = row[\n            "match"\n        ]\n\n        selected_path = resolutions.get(\n            (\n                match.start(),\n                match.end(),\n            )\n        )\n\n        if selected_path is None:\n            status = UNRESOLVED\n            targets = ()\n        else:\n            status = RESOLVED\n            targets = (\n                _strict_path_address(\n                    selected_path\n                ),\n            )\n\n        yield _Candidate(\n            occurrence=_occurrence(\n                text=text,\n                match=match,\n                source_celex=source_celex,\n                source_article=source_article,\n                status=status,\n                targets=targets,\n                reference_kind=str(\n                    row[\n                        "kind"\n                    ]\n                ),\n                detection_pattern="strict_structure",\n            ),\n            priority=10,\n        )\n\n\n'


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
            "Refusing P1-03J5C3B patch: legal_addresses.py "
            "does not match the frozen post-J5C2 checkpoint."
        )

    if (
        xml_hash
        != EXPECTED_XML_PARSER_SHA256
    ):
        raise RuntimeError(
            "Refusing P1-03J5C3B patch: xml_parser.py changed unexpectedly."
        )

    source = TARGET.read_text(
        encoding="utf-8"
    )

    start_marker = (
        "def _strict_structure_candidates(\n"
    )

    end_marker = (
        "\n\ndef _occurrence(\n"
    )

    start = source.find(
        start_marker
    )

    end = source.find(
        end_marker,
        start,
    )

    if (
        start < 0
        or end < 0
    ):
        raise RuntimeError(
            "Could not isolate the current strict candidate generator."
        )

    current_block = source[
        start:end
    ]

    if (
        'detection_pattern="strict_structure"'
        not in current_block
    ):
        raise RuntimeError(
            "Strict candidate generator anchor does not match J5C2."
        )

    patched_source = (
        source[:start]
        + NEW_STRICT_RESOLVER_BLOCK
        + source[end + 2:]
    )

    old_call = '''                _strict_structure_candidates(
                    source_text,
                    source_celex=source_celex,
                    source_article=canonical_source_article,
                ),
'''

    new_call = '''                _strict_structure_candidates(
                    source_text,
                    source_celex=source_celex,
                    source_article=canonical_source_article,
                    structure_context=structure_context,
                    scopes=validated_scopes,
                ),
'''

    patched_source = replace_exact(
        patched_source,
        old_call,
        new_call,
        expected_count=1,
        label="strict generator call",
    )

    shutil.copy2(
        TARGET,
        BACKUP,
    )

    TARGET.write_text(
        patched_source,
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
        "P1-03J5C3B applied: generic active-hierarchy resolution."
    )
    print(
        "Resolved external legal-scope spans remain intentionally "
        "UNRESOLVED for J5C4."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
