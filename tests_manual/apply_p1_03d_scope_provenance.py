from __future__ import annotations

from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "xml_parser.py"
BACKUP = ROOT / "modules" / "xml_parser.py.bak_p1_03d"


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

    if "legal_scopes" in source:
        raise RuntimeError(
            "modules/xml_parser.py already contains 'legal_scopes'; "
            "refusing to apply P1-03D blindly."
        )

    if BACKUP.exists():
        raise RuntimeError(
            f"Backup already exists: {BACKUP}. Refusing to overwrite it."
        )

    shutil.copy2(TARGET, BACKUP)

    source = replace_once(
        source,
        "import config\n",
        "import config\nfrom modules import legal_references\n",
        label="import legal_references",
    )

    source = replace_once(
        source,
        """        self.tab_tag: List = []
        self.tag_type = ""
        self.level = level

        self._state = (
""",
        """        self.tab_tag: List = []
        self.tag_type = ""
        self.level = level

        # Preserve a pointer to the original FORMEX tag for provenance-only
        # processing. This does not change rendered text.
        self.source_tag = (
            soup
            if isinstance(
                soup,
                Tag,
            )
            else None
        )

        self._state = (
""",
        label="GenericTag source_tag",
    )

    helper_block = r"""

class FormexScopeProvenanceError(ValueError):
    pass


def _normalize_scope_article_identifier(value: str) -> str:
    # Normalize FORMEX Article identifiers used in quoted-scope provenance.
    text = str(value or "").strip().upper()

    match = re.fullmatch(
        r"(?P<number>\d+)(?P<suffix>[A-Z]*)",
        text,
    )

    if match is None:
        return text

    return (
        str(int(match.group("number")))
        + match.group("suffix")
    )


def _render_generic_with_scope_spans(
    tag: GenericTag,
) -> tuple[str, List[Dict]]:
    # Re-render one GenericTag while collecting exact QUOT.S spans.
    # The caller compares this result to GenericTag.__str__ and fails closed
    # if the two representations ever diverge.
    if not tag.emits_output:
        return "", []

    parts: List[str] = []
    scopes: List[Dict] = []
    current_length = 0

    def append_text(value: str) -> None:
        nonlocal current_length
        parts.append(value)
        current_length += len(value)

    if tag.tag_type == "quot.start":
        append_text("‘")

    if tag.tag_type == "quot.end":
        append_text("’")

    if tag.tag_type == "no.p":
        append_text("\t" * tag.level)

    if tag.tag_type in {"item", "parag"}:
        append_text("\n")

    for child in tag.tab_tag:
        child_start = current_length

        if isinstance(child, GenericTag):
            child_text, child_scopes = _render_generic_with_scope_spans(
                child
            )
            append_text(child_text)

            for scope in child_scopes:
                scopes.append(
                    {
                        **scope,
                        "char_start": (
                            child_start + scope["char_start"]
                        ),
                        "char_end": (
                            child_start + scope["char_end"]
                        ),
                    }
                )
            continue

        append_text(str(child))

    if tag.tag_type in {"parag", "p", "alinea"}:
        append_text("\n")

    if tag.tag_type in {"no.p", "no.parag"}:
        append_text(" ")

    rendered = "".join(parts)

    if (
        tag.tag_type == "quot.s"
        and tag.source_tag is not None
    ):
        nested_article_ids = [
            _normalize_scope_article_identifier(
                nested.attrs.get("identifier", "")
            )
            for nested in tag.source_tag.find_all("article")
            if str(
                nested.attrs.get("identifier", "")
            ).strip()
        ]

        # Only quotations containing nested ARTICLE elements are promoted to
        # legal scopes. Ordinary quotations remain outside this POC contract.
        if nested_article_ids:
            scopes.append(
                {
                    "scope_kind": "QUOT.S",
                    "scope_level": str(
                        tag.source_tag.attrs.get("level", "")
                    ),
                    "char_start": 0,
                    "char_end": len(rendered),
                    "nested_article_ids": nested_article_ids,
                }
            )

    return rendered, scopes


def _scope_evidence_line(
    prefix: str,
    *,
    char_start: int,
    char_end: int,
) -> str:
    # Extract the rendered line that contains the selected act citation.
    left_newline = max(
        prefix.rfind("\n", 0, char_start),
        prefix.rfind("\r", 0, char_start),
    )

    right_candidates = [
        value
        for value in (
            prefix.find("\n", char_end),
            prefix.find("\r", char_end),
        )
        if value >= 0
    ]

    right_newline = (
        min(right_candidates)
        if right_candidates
        else len(prefix)
    )

    line = prefix[
        left_newline + 1:
        right_newline
    ].strip()

    if line:
        return line

    radius = 180
    return prefix[
        max(0, char_start - radius):
        min(len(prefix), char_end + radius)
    ].strip()


def _resolve_quoted_scope_target(
    article_text: str,
    *,
    scope_start: int,
) -> tuple[str, str, str]:
    # Resolve the effective act from the nearest citation in active rendered
    # text immediately before the quoted block.
    prefix = article_text[:scope_start]

    occurrences = legal_references.extract_reference_occurrences(
        prefix,
    )

    if not occurrences:
        return "", "UNRESOLVED", ""

    nearest = max(
        occurrences,
        key=lambda occurrence: (
            occurrence.char_end,
            occurrence.char_start,
        ),
    )

    evidence = _scope_evidence_line(
        prefix,
        char_start=nearest.char_start,
        char_end=nearest.char_end,
    )

    return nearest.target_celex, "RESOLVED", evidence


def _build_article_legal_scopes(
    article: "Article",
    article_text: str,
) -> List[Dict]:
    # Compute Article-level QUOT.S provenance without changing Article text.
    heading = article.dump_text(
        False,
        ("#", " "),
    )
    absolute_offset = len(heading)
    raw_scopes: List[Dict] = []

    for tag in article.tab_tag:
        if isinstance(tag, GenericTag):
            rendered, scopes = _render_generic_with_scope_spans(tag)
            production_rendered = str(tag)

            if rendered != production_rendered:
                raise FormexScopeProvenanceError(
                    "Scope renderer diverged from GenericTag.__str__ "
                    f"in Article {article.art_num!r}."
                )

            for scope in scopes:
                raw_scopes.append(
                    {
                        **scope,
                        "char_start": (
                            absolute_offset
                            + scope["char_start"]
                        ),
                        "char_end": (
                            absolute_offset
                            + scope["char_end"]
                        ),
                    }
                )

            absolute_offset += len(production_rendered)
            continue

        absolute_offset += len(str(tag))

    scopes_out: List[Dict] = []

    for scope in sorted(
        raw_scopes,
        key=lambda value: (
            value["char_start"],
            value["char_end"],
        ),
    ):
        start = scope["char_start"]
        end = scope["char_end"]

        if not (
            0 <= start < end <= len(article_text)
        ):
            raise FormexScopeProvenanceError(
                "Invalid quoted-scope offsets in "
                f"Article {article.art_num!r}: "
                f"{start}:{end} for text length {len(article_text)}."
            )

        (
            target_celex,
            resolution_status,
            evidence_text,
        ) = _resolve_quoted_scope_target(
            article_text,
            scope_start=start,
        )

        scopes_out.append(
            {
                "scope_kind": scope["scope_kind"],
                "scope_level": scope["scope_level"],
                "target_celex": target_celex,
                "resolution_status": resolution_status,
                "char_start": start,
                "char_end": end,
                "evidence_text": evidence_text,
                "nested_article_ids": (
                    scope["nested_article_ids"]
                ),
            }
        )

    return scopes_out

"""

    source = replace_once(
        source,
        """class Article:
    \"\"\"Represent one article selected from the active FORMEX consolidation.\"\"\"
""",
        helper_block
        + """class Article:
    \"\"\"Represent one article selected from the active FORMEX consolidation.\"\"\"
""",
        label="scope helper insertion",
    )

    source = replace_once(
        source,
        """    def dump(self) -> List[Dict]:
        text = str(self)

        return [
            {
                "text":
                    text,

                "text_length":
                    len(text),

                "metadata": {
                    "Article_number":
                        self.art_num,

                    "Article_Title":
                        (
                            f"{self.title} : "
                            f"{self.subtitle}"
                        ).strip(" :"),
                },
            }
        ]
""",
        """    def dump(self) -> List[Dict]:
        text = str(self)

        legal_scopes = _build_article_legal_scopes(
            self,
            text,
        )

        return [
            {
                "text":
                    text,

                "text_length":
                    len(text),

                "legal_scopes":
                    legal_scopes,

                "metadata": {
                    "Article_number":
                        self.art_num,

                    "Article_Title":
                        (
                            f"{self.title} : "
                            f"{self.subtitle}"
                        ).strip(" :"),
                },
            }
        ]
""",
        label="Article.dump legal_scopes",
    )

    source = replace_once(
        source,
        """        return [
            {
                "text": text,
                "text_length": len(text),
                "metadata": {
                    "Article_number": self.art_num,
                    "Article_Title": self.title or self.art_num,
                    "content_type": "annex",
                },
            }
        ]
""",
        """        return [
            {
                "text": text,
                "text_length": len(text),
                "legal_scopes": [],
                "metadata": {
                    "Article_number": self.art_num,
                    "Article_Title": self.title or self.art_num,
                    "content_type": "annex",
                },
            }
        ]
""",
        label="Annex.dump legal_scopes",
    )

    source = replace_once(
        source,
        """        return [
            {
                "text": self.text,
                "text_length": len(self.text),
                "metadata": {
                    "Article_number": self.label,
                    "Article_Title": "Preamble / Recitals",
                    "content_type": "preamble",
                },
            }
        ]
""",
        """        return [
            {
                "text": self.text,
                "text_length": len(self.text),
                "legal_scopes": [],
                "metadata": {
                    "Article_number": self.label,
                    "Article_Title": "Preamble / Recitals",
                    "content_type": "preamble",
                },
            }
        ]
""",
        label="Preamble.dump legal_scopes",
    )

    TARGET.write_text(
        source,
        encoding="utf-8",
    )

    print(f"Patched: {TARGET}")
    print(f"Backup:  {BACKUP}")
    print("P1-03D production patch applied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
