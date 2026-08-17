from __future__ import annotations

from pathlib import Path
import py_compile
import shutil


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "legal_addresses.py"
CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_03i9e_red_pre_i9f_20260815"
    / "modules"
    / "legal_addresses.py"
)
BACKUP = ROOT / "modules" / "legal_addresses.py.bak_p1_03i9g"

OLD_PARAGRAPH_START = '_SUBPARAGRAPH_PARAGRAPH_START_RE = re.compile(\n    r"""\n    (?:\n        ^\n        |\n        [\\r\\n]\n        |\n        [.!?;:]\n        \\s+\n    )\n    (?P<label>\\d{1,2}[A-Za-z]?)\n    \\.\n    \\s+\n    (?=[A-Z])\n    """,\n    re.VERBOSE | re.MULTILINE,\n)\n'
NEW_PARAGRAPH_START = '_SUBPARAGRAPH_PARAGRAPH_START_RE = re.compile(\n    r"""\n    (?:\n        ^\n        |\n        [\\r\\n]\n        |\n        [.!?;:]\n        \\s+\n    )\n    \\s*\n    [\\\'"\\u2018\\u2019\\u201c\\u201d]?\n    \\s*\n    (?P<label>\\d{1,2}[A-Za-z]?)\n    \\.\n    \\s+\n    (?=[A-Z])\n    """,\n    re.VERBOSE | re.MULTILINE,\n)\n'
GRAMMAR_INSERT_MARKER = '_SUBPARAGRAPH_BACKWARD_ARTICLE_RE = re.compile(\n'
PLURAL_GRAMMAR_BLOCK = '# P1-03I9G - reconciled explicit plural subparagraph forms.\n#\n# These are intentionally narrow. I9D2/I9E/I9F proved exactly two\n# missing explicit forms in the CRR corpus:\n#\n#   first and second subparagraphs of this paragraph\n#   first two subparagraphs of this paragraph\n#\n# Do not broaden this grammar here to generic plurals, last/penultimate,\n# or inferred ranges without a separate inventory + RED contract.\n\n_SUBPARAGRAPH_COORDINATED_THIS_PARAGRAPH_RE = re.compile(\n    rf"""\n    \\b\n    (?:\n        the\n        \\s+\n    )?\n    (?P<ordinal1>{_SUBPARAGRAPH_ORDINAL_WORD})\n    \\s+\n    and\n    \\s+\n    (?P<ordinal2>{_SUBPARAGRAPH_ORDINAL_WORD})\n    \\s+\n    subparagraphs\n    \\s+\n    of\n    \\s+\n    this\n    \\s+\n    paragraph\n    \\b\n    """,\n    re.IGNORECASE | re.VERBOSE,\n)\n\n_SUBPARAGRAPH_FIRST_TWO_THIS_PARAGRAPH_RE = re.compile(\n    r"""\n    \\b\n    (?:\n        the\n        \\s+\n    )?\n    first\n    \\s+\n    two\n    \\s+\n    subparagraphs\n    \\s+\n    of\n    \\s+\n    this\n    \\s+\n    paragraph\n    \\b\n    """,\n    re.IGNORECASE | re.VERBOSE,\n)\n\n\n'
CANDIDATE_LOOP_MARKER = '    # P1-03I9 intentionally supports only the safe internal families proven by\n    # I3/I6/I7. Unqualified/deictic and directly external forms fail closed.\n    for ordinal_match in _SUBPARAGRAPH_ORDINAL_RE.finditer(text):\n'
NEW_CANDIDATE_LOOP_HEAD = '    # P1-03I9 intentionally supports only the safe internal families proven by\n    # I3/I6/I7. Unqualified/deictic and directly external forms fail closed.\n    #\n    # P1-03I9G adds only the two explicit plural forms reconciled by\n    # I9D2/I9E/I9F. They resolve to one occurrence carrying two targets.\n\n    for plural_match in (\n        _SUBPARAGRAPH_COORDINATED_THIS_PARAGRAPH_RE.finditer(\n            text\n        )\n    ):\n        ordinal1 = _subparagraph_ordinal_number(\n            plural_match.group(\n                "ordinal1"\n            )\n        )\n        ordinal2 = _subparagraph_ordinal_number(\n            plural_match.group(\n                "ordinal2"\n            )\n        )\n\n        if (\n            ordinal1 is None\n            or ordinal2 is None\n        ):\n            continue\n\n        target_article = _normalize_article_label(\n            source_article\n        )\n        target_paragraph = _subparagraph_containing_paragraph(\n            text,\n            plural_match.start(),\n        )\n\n        if not target_paragraph:\n            continue\n\n        targets = (\n            LegalAddress(\n                article=target_article,\n                paragraph=target_paragraph,\n                subparagraph=ordinal1,\n            ),\n            LegalAddress(\n                article=target_article,\n                paragraph=target_paragraph,\n                subparagraph=ordinal2,\n            ),\n        )\n\n        yield _Candidate(\n            occurrence=_subparagraph_internal_occurrence(\n                text=text,\n                start=plural_match.start(),\n                end=plural_match.end(),\n                source_celex=source_celex,\n                source_article=source_article,\n                targets=targets,\n                reference_kind="SUBPARAGRAPH",\n                detection_pattern="subparagraph_internal",\n            ),\n            priority=92,\n        )\n\n    for plural_match in (\n        _SUBPARAGRAPH_FIRST_TWO_THIS_PARAGRAPH_RE.finditer(\n            text\n        )\n    ):\n        target_article = _normalize_article_label(\n            source_article\n        )\n        target_paragraph = _subparagraph_containing_paragraph(\n            text,\n            plural_match.start(),\n        )\n\n        if not target_paragraph:\n            continue\n\n        targets = (\n            LegalAddress(\n                article=target_article,\n                paragraph=target_paragraph,\n                subparagraph="1",\n            ),\n            LegalAddress(\n                article=target_article,\n                paragraph=target_paragraph,\n                subparagraph="2",\n            ),\n        )\n\n        yield _Candidate(\n            occurrence=_subparagraph_internal_occurrence(\n                text=text,\n                start=plural_match.start(),\n                end=plural_match.end(),\n                source_celex=source_celex,\n                source_article=source_article,\n                targets=targets,\n                reference_kind="SUBPARAGRAPH",\n                detection_pattern="subparagraph_internal",\n            ),\n            priority=92,\n        )\n\n    for ordinal_match in _SUBPARAGRAPH_ORDINAL_RE.finditer(text):\n'


def replace_once(source: str, old: str, new: str, *, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one anchor, found {count}."
        )
    return source.replace(old, new, 1)


def insert_before_once(source: str, marker: str, block: str, *, label: str) -> str:
    count = source.count(marker)
    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one marker, found {count}."
        )
    return source.replace(marker, block + marker, 1)


def main() -> int:
    if not TARGET.exists():
        raise FileNotFoundError(TARGET)

    if not CHECKPOINT.exists():
        raise FileNotFoundError(CHECKPOINT)

    # Critical safety gate: only patch the exact checkpointed I9E/I9F RED state.
    if TARGET.read_bytes() != CHECKPOINT.read_bytes():
        raise RuntimeError(
            "Current modules/legal_addresses.py differs from the "
            "P1-03I9E pre-I9F checkpoint. Refusing to patch."
        )

    backup_reused = False

    if BACKUP.exists():
        if BACKUP.read_bytes() != CHECKPOINT.read_bytes():
            raise RuntimeError(
                "Existing P1-03I9G backup differs from the checkpoint. "
                "Refusing to reuse or overwrite it."
            )
        backup_reused = True

    source = TARGET.read_text(encoding="utf-8")

    for required in (
        "_subparagraph_candidates",
        "_SUBPARAGRAPH_ORDINAL_RE",
        "_SUBPARAGRAPH_PARAGRAPH_START_RE",
        "point_subparagraph",
        "subparagraph_internal",
        r"(?P<article>\d+[A-Za-z]*)",
    ):
        if required not in source:
            raise RuntimeError(
                f"P1-03I9G prerequisite missing: {required!r}."
            )

    for forbidden in (
        "_SUBPARAGRAPH_COORDINATED_THIS_PARAGRAPH_RE",
        "_SUBPARAGRAPH_FIRST_TWO_THIS_PARAGRAPH_RE",
        "P1-03I9G adds only the two explicit plural forms",
    ):
        if forbidden in source:
            raise RuntimeError(
                "P1-03I9G capability appears to be already present "
                f"({forbidden!r}); refusing to patch twice."
            )

    if not BACKUP.exists():
        shutil.copy2(TARGET, BACKUP)

    try:
        patched = replace_once(
            source,
            OLD_PARAGRAPH_START,
            NEW_PARAGRAPH_START,
            label="quote-aware paragraph-start grammar",
        )

        patched = insert_before_once(
            patched,
            GRAMMAR_INSERT_MARKER,
            PLURAL_GRAMMAR_BLOCK,
            label="explicit plural subparagraph grammar",
        )

        patched = replace_once(
            patched,
            CANDIDATE_LOOP_MARKER,
            NEW_CANDIDATE_LOOP_HEAD,
            label="explicit plural candidate generation",
        )

        # Robust block-level self-checks.  Avoid comparing an escaped
        # regex fragment independently: Python source/repr escaping is not
        # a semantic property of the production regex.
        for label, expected_block in (
            (
                "quote-aware paragraph-start grammar",
                NEW_PARAGRAPH_START,
            ),
            (
                "explicit plural grammar",
                PLURAL_GRAMMAR_BLOCK,
            ),
            (
                "explicit plural candidate generation",
                NEW_CANDIDATE_LOOP_HEAD,
            ),
        ):
            if expected_block not in patched:
                raise RuntimeError(
                    f"Post-patch self-check missing block: {label}."
                )

        for token in (
            "subparagraph=ordinal1",
            "subparagraph=ordinal2",
            'subparagraph="1"',
            'subparagraph="2"',
        ):
            if token not in patched:
                raise RuntimeError(
                    f"Post-patch self-check missing semantic token: {token!r}."
                )

        # Preserve the already-correct multi-letter Article grammar.
        if r"(?P<article>\d+[A-Za-z]*)" not in patched:
            raise RuntimeError(
                "Multi-letter Article-ID grammar was unexpectedly lost."
            )

        TARGET.write_text(patched, encoding="utf-8")

        # Restore automatically on any syntax failure.
        py_compile.compile(str(TARGET), doraise=True)

    except Exception:
        shutil.copy2(BACKUP, TARGET)
        raise

    print(f"Patched: {TARGET}")
    print(f"Backup:  {BACKUP}")
    print(
        "Backup status: "
        + (
            "REUSED (identical to checkpoint)"
            if backup_reused
            else "CREATED"
        )
    )
    print("P1-03I9G reconciled subparagraph patch applied.")
    print(
        "Changes: quote-aware paragraph boundary + "
        "coordinated plural + first-two plural."
    )
    print("Production syntax: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
