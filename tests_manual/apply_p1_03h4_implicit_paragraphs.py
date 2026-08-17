from __future__ import annotations

from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "legal_addresses.py"
BACKUP = ROOT / "modules" / "legal_addresses.py.bak_p1_03h4"

REGEX_BLOCK = '\n\n_PARAGRAPH_IMPLICIT_CURRENT_RE = re.compile(\n    rf"""\n    \\b\n    paragraphs\n    \\s+\n    (?P<values>\n        {_PARAGRAPH_TOKEN}\n        (?:\n            (?:\n                {_LIST_SEPARATOR}\n                |\n                {_RANGE_SEPARATOR}\n            )\n            {_PARAGRAPH_TOKEN}\n        )+\n    )\n    """,\n    re.IGNORECASE | re.VERBOSE,\n)\n\n\n_IMMEDIATE_OF_QUALIFIER_RE = re.compile(\n    r"^\\s+of\\b",\n    re.IGNORECASE,\n)\n\n'
CANDIDATE_BLOCK = '\n\ndef _paragraph_implicit_candidates(\n    text: str,\n    *,\n    source_celex: str,\n    source_article: str,\n) -> Iterable[_Candidate]:\n    """Yield safe unqualified plural paragraph references.\n\n    This deliberately handles only plural list/range phrases that have at\n    least two paragraph values, for example::\n\n        paragraphs 1 and 2\n        paragraphs 1, 2 and 3\n        paragraphs 3 to 6\n\n    The phrase is treated as relative to ``source_article`` only when it is\n    not immediately followed by an ``of ...`` qualifier.\n\n    The qualifier guard is intentionally fail-closed.  It excludes, among\n    other forms::\n\n        paragraphs ... of this Article\n        paragraphs ... of that Article\n        paragraphs ... of those Articles\n        paragraphs ... of Article 92\n        paragraphs ... of IAS 39\n\n    Those forms either already have a more specific resolver or require a\n    separately tested antecedent/external-context rule.\n\n    When ``source_article`` is empty the generic extraction layer converts the\n    relative RESOLVED candidate to ``UNRESOLVED`` rather than inventing a\n    target Article.\n    """\n    for match in _PARAGRAPH_IMPLICIT_CURRENT_RE.finditer(\n        text\n    ):\n        following = text[\n            match.end():\n        ]\n\n        if _IMMEDIATE_OF_QUALIFIER_RE.match(\n            following\n        ):\n            continue\n\n        targets = _expand_paragraph_values(\n            match.group(\n                "values"\n            ),\n            source_article,\n        )\n\n        if not targets:\n            continue\n\n        yield _Candidate(\n            occurrence=_occurrence(\n                text=text,\n                match=match,\n                source_celex=source_celex,\n                source_article=source_article,\n                status=RESOLVED,\n                targets=targets,\n                reference_kind="PARAGRAPH",\n                detection_pattern="paragraph_implicit_current",\n            ),\n            priority=85,\n        )\n\n'


def insert_before_once(
    text: str,
    marker: str,
    block: str,
    *,
    label: str,
) -> str:
    count = text.count(marker)

    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one marker, found {count}."
        )

    return text.replace(
        marker,
        block + marker,
        1,
    )


def replace_once(
    text: str,
    old: str,
    new: str,
    *,
    label: str,
) -> str:
    count = text.count(old)

    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one anchor, found {count}."
        )

    return text.replace(
        old,
        new,
        1,
    )


def main() -> int:
    if not TARGET.exists():
        raise FileNotFoundError(TARGET)

    source = TARGET.read_text(
        encoding="utf-8"
    )

    if "paragraph_implicit_current" in source:
        raise RuntimeError(
            "modules/legal_addresses.py already contains the P1-03H "
            "implicit paragraph capability; refusing to patch blindly."
        )

    for prerequisite in (
        "effective_scope_celex",
        "external_target_celex",
        "_PARAGRAPH_THIS_ARTICLE_RE",
        "_expand_paragraph_values",
        "_paragraph_candidates",
    ):
        if prerequisite not in source:
            raise RuntimeError(
                f"P1-03H prerequisite missing: {prerequisite!r}."
            )

    if BACKUP.exists():
        raise RuntimeError(
            f"Backup already exists: {BACKUP}. Refusing to overwrite it."
        )

    shutil.copy2(
        TARGET,
        BACKUP,
    )

    try:
        source = insert_before_once(
            source,
            "_POINT_OF_ARTICLE_RE = re.compile(",
            REGEX_BLOCK,
            label="implicit paragraph grammar insertion",
        )

        source = insert_before_once(
            source,
            "def _point_of_article_candidates(",
            CANDIDATE_BLOCK,
            label="implicit paragraph candidate builder insertion",
        )

        old_iterator = (
            "        _paragraph_candidates(\n"
            "            source_text,\n"
            "            source_celex=source_celex,\n"
            "            source_article=canonical_source_article,\n"
            "        ),\n"
            "        _point_of_article_candidates(\n"
        )

        new_iterator = (
            "        _paragraph_candidates(\n"
            "            source_text,\n"
            "            source_celex=source_celex,\n"
            "            source_article=canonical_source_article,\n"
            "        ),\n"
            "        _paragraph_implicit_candidates(\n"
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
            label="implicit paragraph candidate iterator registration",
        )

    except Exception:
        shutil.copy2(
            BACKUP,
            TARGET,
        )
        raise

    TARGET.write_text(
        source,
        encoding="utf-8",
    )

    print(f"Patched: {TARGET}")
    print(f"Backup:  {BACKUP}")
    print(
        "P1-03H4 implicit same-Article paragraph production patch applied."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
