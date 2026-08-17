from __future__ import annotations

from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "legal_addresses.py"
BACKUP = ROOT / "modules" / "legal_addresses.py.bak_p1_03i9"

GRAMMAR_BLOCK = '\n# ---------------------------------------------------------------------------\n# P1-03I9 - safe internal subparagraph grammar\n# ---------------------------------------------------------------------------\n\n_SUBPARAGRAPH_ORDINAL_WORD = (\n    r"first|second|third|fourth|fifth|sixth|seventh|"\n    r"eighth|ninth|tenth|eleventh|twelfth|last|penultimate"\n)\n\n_SUBPARAGRAPH_ORDINAL_NUMBER = {\n    "first": "1",\n    "second": "2",\n    "third": "3",\n    "fourth": "4",\n    "fifth": "5",\n    "sixth": "6",\n    "seventh": "7",\n    "eighth": "8",\n    "ninth": "9",\n    "tenth": "10",\n    "eleventh": "11",\n    "twelfth": "12",\n}\n\n_SUBPARAGRAPH_POINT_TOKEN = (\n    r"\\([A-Za-z0-9ivxlcdmIVXLCDM]+\\)"\n    r"(?:\\([A-Za-z0-9ivxlcdmIVXLCDM]+\\))?"\n)\n\n_SUBPARAGRAPH_POINT_EXPR = (\n    rf"{_SUBPARAGRAPH_POINT_TOKEN}"\n    rf"(?:"\n    rf"\\s*(?:,|and|or|to|–|—|-)\\s*"\n    rf"{_SUBPARAGRAPH_POINT_TOKEN}"\n    rf")*"\n)\n\n_SUBPARAGRAPH_ORDINAL_RE = re.compile(\n    rf"""\n    \\b\n    (?:\n        the\n        \\s+\n    )?\n    (?P<ordinal>{_SUBPARAGRAPH_ORDINAL_WORD})\n    \\s+\n    subparagraph\n    \\b\n    """,\n    re.IGNORECASE | re.VERBOSE,\n)\n\n_SUBPARAGRAPH_BACKWARD_ARTICLE_RE = re.compile(\n    r"""\n    Article\n    \\s+\n    (?P<article>\\d+[A-Za-z]*)\n    (?:\n        \\(\n            (?P<paragraph>\\d+[A-Za-z]*)\n        \\)\n    )?\n    \\s*\n    ,\n    \\s*\n    $\n    """,\n    re.IGNORECASE | re.VERBOSE,\n)\n\n_SUBPARAGRAPH_BACKWARD_PARAGRAPH_RE = re.compile(\n    r"""\n    paragraph\n    \\s+\n    (?P<paragraph>\\d+[A-Za-z]*)\n    \\s*\n    ,\n    \\s*\n    $\n    """,\n    re.IGNORECASE | re.VERBOSE,\n)\n\n_SUBPARAGRAPH_FORWARD_PARAGRAPH_RE = re.compile(\n    r"""\n    ^\n    \\s+\n    of\n    \\s+\n    paragraph\n    \\s+\n    (?P<paragraph>\\d+[A-Za-z]*)\n    (?:\n        \\s+\n        of\n        \\s+\n        (?:\n            (?P<this_article>this\\s+Article)\n            |\n            (?P<that_article>that\\s+Article)\n            |\n            Article\n            \\s+\n            (?P<article>\\d+[A-Za-z]*)\n        )\n    )?\n    """,\n    re.IGNORECASE | re.VERBOSE,\n)\n\n_SUBPARAGRAPH_FORWARD_THIS_PARAGRAPH_RE = re.compile(\n    r"^\\s+of\\s+this\\s+paragraph\\b",\n    re.IGNORECASE,\n)\n\n_SUBPARAGRAPH_FORWARD_ARTICLE_RE = re.compile(\n    r"""\n    ^\n    \\s+\n    of\n    \\s+\n    Article\n    \\s+\n    (?P<article>\\d+[A-Za-z]*)\n    (?:\n        \\(\n            (?P<paragraph>\\d+[A-Za-z]*)\n        \\)\n    )?\n    """,\n    re.IGNORECASE | re.VERBOSE,\n)\n\n_SUBPARAGRAPH_FORWARD_THIS_ARTICLE_RE = re.compile(\n    r"^\\s+of\\s+this\\s+Article\\b",\n    re.IGNORECASE,\n)\n\n_SUBPARAGRAPH_FORWARD_THAT_ARTICLE_RE = re.compile(\n    r"^\\s+of\\s+that\\s+Article\\b",\n    re.IGNORECASE,\n)\n\n_SUBPARAGRAPH_POINT_BEFORE_RE = re.compile(\n    rf"""\n    points?\n    \\s+\n    (?P<points>{_SUBPARAGRAPH_POINT_EXPR})\n    \\s+\n    of\n    \\s+\n    (?:\n        the\n        \\s+\n    )?\n    $\n    """,\n    re.IGNORECASE | re.VERBOSE,\n)\n\n_SUBPARAGRAPH_POINT_AFTER_RE = re.compile(\n    rf"""\n    ^\n    \\s*\n    ,\n    \\s*\n    points?\n    \\s+\n    (?P<points>{_SUBPARAGRAPH_POINT_EXPR})\n    """,\n    re.IGNORECASE | re.VERBOSE,\n)\n\n_SUBPARAGRAPH_DIRECT_EXTERNAL_AFTER_RE = re.compile(\n    rf"""\n    ^\n    \\s*\n    (?:\n        ,\n        \\s*\n        points?\n        \\s+\n        {_SUBPARAGRAPH_POINT_EXPR}\n    )?\n    \\s*\n    ,\n    ?\n    \\s*\n    of\n    \\s+\n    (?:Regulation|Directive|Decision)\n    \\b\n    """,\n    re.IGNORECASE | re.VERBOSE,\n)\n\n_SUBPARAGRAPH_PARAGRAPH_START_RE = re.compile(\n    r"""\n    (?:\n        ^\n        |\n        [\\r\\n]\n        |\n        [.!?;:]\n        \\s+\n    )\n    (?P<label>\\d{1,2}[A-Za-z]?)\n    \\.\n    \\s+\n    (?=[A-Z])\n    """,\n    re.VERBOSE | re.MULTILINE,\n)\n\n_SUBPARAGRAPH_POINT_ATOM_RE = re.compile(\n    r"\\(([A-Za-z0-9ivxlcdmIVXLCDM]+)\\)",\n)\n\n'
CANDIDATE_BLOCK = '\ndef _subparagraph_ordinal_number(\n    raw_ordinal: str,\n) -> Optional[str]:\n    # Numeric ordinals are safe in the text-only production layer.\n    return _SUBPARAGRAPH_ORDINAL_NUMBER.get(\n        str(raw_ordinal or "").strip().casefold()\n    )\n\n\ndef _subparagraph_containing_paragraph(\n    text: str,\n    position: int,\n) -> Optional[str]:\n    prefix = text[:max(0, int(position))]\n    matches = list(\n        _SUBPARAGRAPH_PARAGRAPH_START_RE.finditer(prefix)\n    )\n    if not matches:\n        return None\n    return _normalize_simple_token(matches[-1].group("label"))\n\n\ndef _subparagraph_point_components(\n    raw_values: str,\n) -> Tuple[Tuple[str, Optional[str]], ...]:\n    tokens = re.findall(\n        _SUBPARAGRAPH_POINT_TOKEN,\n        str(raw_values or ""),\n        flags=re.IGNORECASE,\n    )\n    result = []\n    for token in tokens:\n        atoms = _SUBPARAGRAPH_POINT_ATOM_RE.findall(token)\n        if not atoms:\n            continue\n        if len(atoms) > 2:\n            return ()\n        point = _normalize_point_token(atoms[0])\n        subpoint = (\n            _normalize_point_token(atoms[1])\n            if len(atoms) == 2\n            else None\n        )\n        if point is None:\n            continue\n        result.append((point, subpoint))\n    return tuple(result)\n\n\ndef _subparagraph_direct_external_after(\n    text: str,\n    position: int,\n) -> bool:\n    tail = text[\n        max(0, int(position)):\n        min(len(text), int(position) + 220)\n    ]\n    return (\n        _SUBPARAGRAPH_DIRECT_EXTERNAL_AFTER_RE.match(tail)\n        is not None\n    )\n\n\ndef _subparagraph_internal_occurrence(\n    *,\n    text: str,\n    start: int,\n    end: int,\n    source_celex: str,\n    source_article: str,\n    targets: Sequence[LegalAddress],\n    reference_kind: str,\n    detection_pattern: str,\n) -> InternalReferenceOccurrence:\n    return InternalReferenceOccurrence(\n        source_celex=source_celex,\n        source_article=source_article,\n        matched_text=text[start:end],\n        char_start=start,\n        char_end=end,\n        resolution_status=RESOLVED,\n        targets=tuple(targets),\n        reference_kind=reference_kind,\n        detection_pattern=detection_pattern,\n        external_act_text="",\n    )\n\n\ndef _subparagraph_candidates(\n    text: str,\n    *,\n    source_celex: str,\n    source_article: str,\n) -> Iterable[_Candidate]:\n    # P1-03I9 intentionally supports only the safe internal families proven by\n    # I3/I6/I7. Unqualified/deictic and directly external forms fail closed.\n    for ordinal_match in _SUBPARAGRAPH_ORDINAL_RE.finditer(text):\n        ordinal = _subparagraph_ordinal_number(\n            ordinal_match.group("ordinal")\n        )\n        if ordinal is None:\n            continue\n\n        prefix_start = max(0, ordinal_match.start() - 180)\n        prefix = text[prefix_start:ordinal_match.start()]\n        suffix = text[\n            ordinal_match.end():\n            min(len(text), ordinal_match.end() + 280)\n        ]\n\n        target_article: Optional[str] = None\n        target_paragraph: Optional[str] = None\n        anchor_end = ordinal_match.end()\n\n        backward_article = _SUBPARAGRAPH_BACKWARD_ARTICLE_RE.search(prefix)\n        backward_paragraph = _SUBPARAGRAPH_BACKWARD_PARAGRAPH_RE.search(prefix)\n\n        if backward_article is not None:\n            target_article = _normalize_article_label(\n                backward_article.group("article")\n            )\n            target_paragraph = _normalize_simple_token(\n                backward_article.group("paragraph")\n            )\n        elif backward_paragraph is not None:\n            target_article = _normalize_article_label(source_article)\n            target_paragraph = _normalize_simple_token(\n                backward_paragraph.group("paragraph")\n            )\n        else:\n            forward_paragraph = _SUBPARAGRAPH_FORWARD_PARAGRAPH_RE.match(\n                suffix\n            )\n            forward_article = _SUBPARAGRAPH_FORWARD_ARTICLE_RE.match(\n                suffix\n            )\n\n            if forward_paragraph is not None:\n                if forward_paragraph.group("that_article"):\n                    continue\n                target_article = (\n                    _normalize_article_label(\n                        forward_paragraph.group("article")\n                    )\n                    if forward_paragraph.group("article")\n                    else _normalize_article_label(source_article)\n                )\n                target_paragraph = _normalize_simple_token(\n                    forward_paragraph.group("paragraph")\n                )\n                anchor_end = ordinal_match.end() + forward_paragraph.end()\n\n            elif _SUBPARAGRAPH_FORWARD_THIS_PARAGRAPH_RE.match(\n                suffix\n            ) is not None:\n                target_article = _normalize_article_label(source_article)\n                target_paragraph = _subparagraph_containing_paragraph(\n                    text,\n                    ordinal_match.start(),\n                )\n                this_paragraph_match = (\n                    _SUBPARAGRAPH_FORWARD_THIS_PARAGRAPH_RE.match(\n                        suffix\n                    )\n                )\n                assert this_paragraph_match is not None\n                anchor_end = (\n                    ordinal_match.end()\n                    + this_paragraph_match.end()\n                )\n\n            elif forward_article is not None:\n                target_article = _normalize_article_label(\n                    forward_article.group("article")\n                )\n                target_paragraph = _normalize_simple_token(\n                    forward_article.group("paragraph")\n                )\n                anchor_end = ordinal_match.end() + forward_article.end()\n\n            elif (\n                _SUBPARAGRAPH_FORWARD_THIS_ARTICLE_RE.match(suffix)\n                is not None\n                or _SUBPARAGRAPH_FORWARD_THAT_ARTICLE_RE.match(suffix)\n                is not None\n            ):\n                continue\n            else:\n                continue\n\n        if target_article is None:\n            target_article = ""\n\n        if _subparagraph_direct_external_after(text, anchor_end):\n            continue\n\n        span_start = ordinal_match.start()\n        span_end = ordinal_match.end()\n        point_values = ""\n\n        point_before = _SUBPARAGRAPH_POINT_BEFORE_RE.search(prefix)\n        if point_before is not None:\n            span_start = prefix_start + point_before.start()\n            point_values = point_before.group("points")\n\n        point_after = _SUBPARAGRAPH_POINT_AFTER_RE.match(suffix)\n        if point_after is not None:\n            point_after_end = ordinal_match.end() + point_after.end()\n            if _subparagraph_direct_external_after(\n                text,\n                point_after_end,\n            ):\n                continue\n            span_end = point_after_end\n            point_values = point_after.group("points")\n\n        base = LegalAddress(\n            article=target_article,\n            paragraph=target_paragraph,\n            subparagraph=ordinal,\n        )\n\n        if point_values:\n            components = _subparagraph_point_components(point_values)\n            if not components:\n                continue\n            targets = tuple(\n                LegalAddress(\n                    article=base.article,\n                    paragraph=base.paragraph,\n                    subparagraph=base.subparagraph,\n                    point=point,\n                    subpoint=subpoint,\n                )\n                for point, subpoint in components\n            )\n            yield _Candidate(\n                occurrence=_subparagraph_internal_occurrence(\n                    text=text,\n                    start=span_start,\n                    end=span_end,\n                    source_celex=source_celex,\n                    source_article=source_article,\n                    targets=targets,\n                    reference_kind="POINT",\n                    detection_pattern="point_subparagraph",\n                ),\n                priority=94,\n            )\n            continue\n\n        yield _Candidate(\n            occurrence=_subparagraph_internal_occurrence(\n                text=text,\n                start=span_start,\n                end=span_end,\n                source_celex=source_celex,\n                source_article=source_article,\n                targets=(base,),\n                reference_kind="SUBPARAGRAPH",\n                detection_pattern="subparagraph_internal",\n            ),\n            priority=92,\n        )\n\n\n'


def insert_before_once(text: str, marker: str, block: str, *, label: str) -> str:
    count = text.count(marker)
    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one marker, found {count}."
        )
    return text.replace(marker, block + marker, 1)


def replace_once(text: str, old: str, new: str, *, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one anchor, found {count}."
        )
    return text.replace(old, new, 1)


def main() -> int:
    if not TARGET.exists():
        raise FileNotFoundError(TARGET)

    source = TARGET.read_text(encoding="utf-8")

    for forbidden in (
        "subparagraph_internal",
        "point_subparagraph",
        "_subparagraph_candidates",
    ):
        if forbidden in source:
            raise RuntimeError(
                "P1-03I9 capability appears to be already present "
                f"({forbidden!r}); refusing to patch blindly."
            )

    for prerequisite in (
        "effective_scope_celex",
        "external_target_celex",
        "paragraph_implicit_current",
        "_paragraph_implicit_candidates",
        "_point_relative_candidates",
        "_select_non_overlapping",
        "subparagraph: Optional[str]",
        "subpoint: Optional[str]",
    ):
        if prerequisite not in source:
            raise RuntimeError(
                f"P1-03I9 prerequisite missing: {prerequisite!r}."
            )

    if BACKUP.exists():
        raise RuntimeError(
            f"Backup already exists: {BACKUP}. Refusing to overwrite it."
        )

    shutil.copy2(TARGET, BACKUP)

    try:
        source = insert_before_once(
            source,
            "_POINT_OF_ARTICLE_RE = re.compile(",
            GRAMMAR_BLOCK,
            label="subparagraph grammar insertion",
        )

        source = insert_before_once(
            source,
            "def _point_of_article_candidates(",
            CANDIDATE_BLOCK,
            label="subparagraph candidate-builder insertion",
        )

        old_iterator = (
            "        _paragraph_implicit_candidates(\n"
            "            source_text,\n"
            "            source_celex=source_celex,\n"
            "            source_article=canonical_source_article,\n"
            "        ),\n"
            "        _point_of_article_candidates(\n"
        )

        new_iterator = (
            "        _paragraph_implicit_candidates(\n"
            "            source_text,\n"
            "            source_celex=source_celex,\n"
            "            source_article=canonical_source_article,\n"
            "        ),\n"
            "        _subparagraph_candidates(\n"
            "            source_text,\n"
            "            source_celex=source_celex,\n"
            "            source_article=canonical_source_article,\n"
            "        ),\n"
            "        _point_of_article_candidates(\n"
        )

        source = replace_once(
            source,
            old_iterator,
            new_iterator,
            label="subparagraph candidate iterator registration",
        )

        old_relative_set = (
            '                in {\n'
            '                    "PARAGRAPH",\n'
            '                    "POINT",\n'
            '                    "DEICTIC_ARTICLE",\n'
            '                }\n'
        )

        new_relative_set = (
            '                in {\n'
            '                    "PARAGRAPH",\n'
            '                    "SUBPARAGRAPH",\n'
            '                    "POINT",\n'
            '                    "DEICTIC_ARTICLE",\n'
            '                }\n'
        )

        source = replace_once(
            source,
            old_relative_set,
            new_relative_set,
            label="missing-source fail-closed kind registration",
        )

    except Exception:
        shutil.copy2(BACKUP, TARGET)
        raise

    TARGET.write_text(source, encoding="utf-8")

    print(f"Patched: {TARGET}")
    print(f"Backup:  {BACKUP}")
    print(
        "P1-03I9 internal subparagraph + point composition patch applied."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
