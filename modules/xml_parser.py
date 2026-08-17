"""Étape 3 : parsing XML/Formex -> JSON + TXT.

Cette version reprend la logique existante et ajoute :
- traitement de plusieurs XML par CELEX ;
- préambule/considérants ;
- annexes ;
- traçabilité du fichier source.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Callable, Dict, List, Optional
from unicodedata import normalize

from bs4 import BeautifulSoup, NavigableString, ProcessingInstruction, Tag
from joblib import Parallel, delayed

import config
from modules import legal_references


# =============================================================================
# FORMEX CONSOLIDATION STATE
# =============================================================================

_PI_ATTRIBUTE_RE = re.compile(
    r"""([A-Za-z_][A-Za-z0-9_.:-]*)\s*=\s*(["'])(.*?)\2""",
    re.DOTALL,
)


class FormexModificationError(ValueError):
    """Raised when FORMEX modification processing instructions are inconsistent."""


class FormexModificationState:
    """Track nested FORMEX modification scopes in document order.

    FORMEX consolidated acts use processing instructions such as CLG.MDFO
    and CLG.MDFC to delimit INSERTED, REPLACED and DELETED modification
    scopes.

    The previous implementation represented the state with a single boolean.
    That model was incorrect for nested modifications because opening an
    INSERTED or REPLACED scope inside a DELETED scope could accidentally
    reactivate deleted content.

    This class maintains the complete stack of currently open modification
    frames. Content is suppressed whenever at least one open frame carries
    ACTION="DELETED".

    A single instance must be shared while traversing one legal body so that
    processing instructions remain ordered even when a modification scope
    crosses XML element boundaries.
    """

    OPEN_TARGET = "CLG.MDFO"
    CLOSE_TARGET = "CLG.MDFC"
    DELETED_ACTION = "DELETED"

    def __init__(self) -> None:
        self._stack: List[Dict[str, str]] = []
        self._issues: List[str] = []

    @property
    def suppressed(self) -> bool:
        """Return whether the current FORMEX position is legally deleted."""
        return any(
            frame.get("ACTION", "").upper() == self.DELETED_ACTION
            for frame in self._stack
        )

    @staticmethod
    def _parse_processing_instruction(
        instruction: ProcessingInstruction,
    ) -> tuple[str, Dict[str, str]]:
        """Parse a BeautifulSoup processing instruction.

        Returns:
            A tuple containing the upper-case PI target and an upper-case-keyed
            attribute dictionary.
        """
        raw = str(instruction).strip().strip("?").strip()

        if not raw:
            return "", {}

        target = raw.split(None, 1)[0].upper()

        attributes = {
            key.upper(): value
            for key, _quote, value in _PI_ATTRIBUTE_RE.findall(raw)
        }

        return target, attributes

    @staticmethod
    def _matches(
        opening: Dict[str, str],
        closing: Dict[str, str],
    ) -> bool:
        """Return whether an opening and closing modification frame match."""
        close_id = closing.get("ID")
        close_ref = closing.get("IDREF")

        # Synthetic/minimal FORMEX snippets may omit identifiers. In that
        # situation the modification stream is treated as ordinary LIFO.
        if not close_id and not close_ref:
            return True

        return bool(
            (close_ref and opening.get("ID") == close_ref)
            or
            (close_id and opening.get("IDREF") == close_id)
        )

    @staticmethod
    def _frame_label(
        frame: Dict[str, str],
    ) -> str:
        """Return a compact human-readable label for diagnostics."""
        action = frame.get("ACTION", "?")
        identifier = (
            frame.get("ID")
            or frame.get("IDREF")
            or "anonymous"
        )

        return f"{action}:{identifier}"

    def consume(
        self,
        instruction: ProcessingInstruction,
    ) -> None:
        """Update the modification stack from one processing instruction.

        Only CLG.MDFO and CLG.MDFC affect the legal modification state.
        PAGE and every other processing instruction are deliberately neutral.
        """
        target, attributes = self._parse_processing_instruction(
            instruction
        )

        if target == self.OPEN_TARGET:
            self._stack.append(attributes)
            return

        if target != self.CLOSE_TARGET:
            # PAGE and unrelated processing instructions must never change
            # the current deletion state.
            return

        if not self._stack:
            self._issues.append(
                f"Unexpected {self.CLOSE_TARGET} without an open "
                "modification frame."
            )
            return

        close_id = attributes.get("ID")
        close_ref = attributes.get("IDREF")

        # Minimal test fragments can use anonymous open/close instructions.
        # In that case the only meaningful pairing rule is LIFO.
        if not close_id and not close_ref:
            self._stack.pop()
            return

        match_index = None

        for index in range(
            len(self._stack) - 1,
            -1,
            -1,
        ):
            if self._matches(
                self._stack[index],
                attributes,
            ):
                match_index = index
                break

        if match_index is None:
            closing_label = (
                close_id
                or close_ref
                or "anonymous"
            )

            self._issues.append(
                f"Could not match {self.CLOSE_TARGET} "
                f"{closing_label!r} to an open FORMEX "
                "modification frame."
            )
            return

        if match_index != len(self._stack) - 1:
            expected = self._frame_label(
                self._stack[-1]
            )

            actual = self._frame_label(
                self._stack[match_index]
            )

            self._issues.append(
                "Non-LIFO FORMEX modification close detected: "
                f"closing {actual!r} while {expected!r} "
                "is still open."
            )

        self._stack.pop(match_index)

    def validate_complete(
        self,
        *,
        scope: str,
    ) -> None:
        """Validate that a complete legal-body traversal is consistent.

        The parser deliberately fails closed when the modification stream is
        malformed. Producing no document is safer than silently publishing an
        uncertain legal state.
        """
        issues = list(self._issues)

        if self._stack:
            open_frames = ", ".join(
                self._frame_label(frame)
                for frame in self._stack
            )

            issues.append(
                "Unclosed FORMEX modification frame(s): "
                f"{open_frames}."
            )

        if issues:
            raise FormexModificationError(
                f"Invalid FORMEX modification stream in {scope}: "
                + " ".join(issues)
            )


def _consume_processing_instructions(
    node,
    state: FormexModificationState,
) -> None:
    """Consume processing instructions below an intentionally ignored node.

    Some FORMEX structures are outside the current EKB scope. Their visible
    content remains ignored, but their processing instructions still belong
    to the global document-order modification stream and therefore must not
    be skipped.
    """
    if isinstance(node, ProcessingInstruction):
        state.consume(node)
        return

    if isinstance(node, Tag):
        for child in node.contents:
            _consume_processing_instructions(
                child,
                state,
            )


def _collect_active_text_views(
    root: Tag,
    state: FormexModificationState,
) -> Dict[int, str]:
    """Collect stripped active text for a tag and all of its nested tags.

    The subtree is traversed exactly once. This is important because replaying
    the same subtree merely to obtain a subtitle would consume the same
    processing instructions twice.

    Text is collected with semantics equivalent to BeautifulSoup
    ``get_text(strip=True)`` so this P0 correction does not silently alter the
    existing title-formatting behaviour. Title/hierarchy serialization is a
    separate correction.
    """
    buckets: Dict[int, List[str]] = {}

    def visit(
        node,
        ancestors: tuple[Tag, ...],
    ) -> None:
        if isinstance(node, ProcessingInstruction):
            state.consume(node)
            return

        # ProcessingInstruction is a NavigableString subclass in
        # BeautifulSoup, therefore the PI check must always come first.
        if isinstance(node, NavigableString):
            if state.suppressed:
                return

            text = str(node).strip()

            if not text:
                return

            for ancestor in ancestors:
                buckets.setdefault(
                    id(ancestor),
                    [],
                ).append(text)

            return

        if isinstance(node, Tag):
            next_ancestors = (
                *ancestors,
                node,
            )

            for child in node.contents:
                visit(
                    child,
                    next_ancestors,
                )

    visit(
        root,
        (),
    )

    return {
        key: "".join(parts)
        for key, parts in buckets.items()
    }


class TextTag:
    def __init__(self, soup):
        self.soup = soup

    def __str__(self):
        return str(self.soup)


class GenericTag:
    """Render generic FORMEX content using the active legal state."""

    EXCLUDED_TAGS = {
        "note",
    }

    # Structural separators used only when Article rendering explicitly opts
    # in. Inline FORMEX tags remain untouched so mathematical identifiers and
    # ordinary inline formatting are not split.
    STRUCTURAL_SUFFIXES = {
        "term": " ",
        "dlist.item": "\n",
        "ti.art": "\n",
        "sti.art": "\n",
        "cell": "\t",
        "row": "\n",
    }

    def __init__(
        self,
        soup,
        level: int = 0,
        modification_state: FormexModificationState | None = None,
        structural_boundaries: bool = False,
    ):
        self.tab_tag: List = []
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

        # P1-03G4: structural whitespace is intentionally opt-in. The policy
        # has been validated on Article rendering only; Annex/document header
        # rendering keeps the historical behavior.
        self._structural_boundaries = bool(
            structural_boundaries
        )

        self._state = (
            modification_state
            or FormexModificationState()
        )

        self._emits_output = False

        # BeautifulSoup ProcessingInstruction inherits from NavigableString.
        # It must therefore be handled before ordinary text.
        if isinstance(
            soup,
            ProcessingInstruction,
        ):
            self._state.consume(soup)
            return

        if getattr(
            soup,
            "name",
            None,
        ) == "item":
            self.level += 1

        if isinstance(
            soup,
            NavigableString,
        ):
            self.tag_type = "TXT"

            if not self._state.suppressed:
                self.tab_tag.append(
                    TextTag(soup)
                )

                self._emits_output = True

            return

        if not isinstance(
            soup,
            Tag,
        ):
            return

        self.tag_type = soup.name

        entered_active = (
            not self._state.suppressed
        )

        if self.tag_type in self.EXCLUDED_TAGS:
            # Notes remain outside the current corpus contract, but any PI
            # occurring inside them still belongs to the legal-state stream.
            _consume_processing_instructions(
                soup,
                self._state,
            )
            return

        for child in soup.contents:
            rendered_child = GenericTag(
                child,
                self.level,
                modification_state=self._state,
                structural_boundaries=self._structural_boundaries,
            )

            if rendered_child.emits_output:
                self.tab_tag.append(
                    rendered_child
                )

        # Preserve formatting wrappers that were active when entered. Also
        # allow a wrapper entered while suppressed to emit content if the
        # deletion scope legitimately closes inside that wrapper.
        self._emits_output = (
            entered_active
            or any(
                child.emits_output
                for child in self.tab_tag
            )
        )

    @property
    def emits_output(self) -> bool:
        """Return whether this node contributes to the rendered output."""
        return self._emits_output

    @property
    def structural_suffix(self) -> str:
        """Return the validated plain-text separator for this FORMEX node.

        The separator policy is deliberately enabled only for Article body
        rendering. This keeps inline tags joined and preserves the historical
        behavior for Annexes and document-header fields.
        """
        if not self._structural_boundaries:
            return ""

        return self.STRUCTURAL_SUFFIXES.get(
            str(
                self.tag_type or ""
            ).casefold(),
            "",
        )

    def __str__(self):
        if not self._emits_output:
            return ""

        out = ""

        if self.tag_type == "quot.start":
            out += "‘"

        if self.tag_type == "quot.end":
            out += "’"

        if self.tag_type == "no.p":
            out += "\t" * self.level

        if self.tag_type in {
            "item",
            "parag",
        }:
            out += "\n"

        for tag in self.tab_tag:
            out += str(tag)

        if self.tag_type in {
            "parag",
            "p",
            "alinea",
        }:
            out += "\n"

        if self.tag_type in {
            "no.p",
            "no.parag",
        }:
            out += " "

        out += self.structural_suffix

        return out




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

    # Mirror the exact production Article-rendering boundary policy. The
    # subsequent equality check against GenericTag.__str__ remains the
    # fail-closed guard against offset drift.
    append_text(
        tag.structural_suffix
    )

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

class Article:
    """Represent one article selected from the active FORMEX consolidation."""

    def __init__(
        self,
        soup,
        level: int = 0,
        modification_state: FormexModificationState | None = None,
    ):
        self.tab_tag: List = []
        self.title = ""
        self.subtitle = ""
        self.level = level

        self.art_num = soup.attrs.get(
            "identifier",
            "",
        )

        self._state = (
            modification_state
            or FormexModificationState()
        )

        entered_active = (
            not self._state.suppressed
        )

        for tag in soup.contents:
            if isinstance(
                tag,
                ProcessingInstruction,
            ):
                self._state.consume(tag)
                continue

            name = getattr(
                tag,
                "name",
                None,
            )

            if name == "ti.art":
                views = _collect_active_text_views(
                    tag,
                    self._state,
                )

                self.title = normalize(
                    "NFKD",
                    views.get(
                        id(tag),
                        "",
                    ),
                )

                continue

            if name == "sti.art":
                views = _collect_active_text_views(
                    tag,
                    self._state,
                )

                self.subtitle = normalize(
                    "NFKD",
                    views.get(
                        id(tag),
                        "",
                    ),
                )

                continue

            rendered = GenericTag(
                tag,
                level,
                modification_state=self._state,
                structural_boundaries=True,
            )

            if rendered.emits_output:
                self.tab_tag.append(
                    rendered
                )

        # A direct Article encountered while a parent DELETED scope is open
        # must not be emitted merely because its XML element exists.
        #
        # Conversely, if a cross-element modification legitimately closes
        # inside the Article and active content appears afterwards, the Article
        # remains eligible.
        self._include_in_parent = (
            entered_active
            or bool(self.title)
            or bool(self.subtitle)
            or bool(self.tab_tag)
        )

    @property
    def include_in_parent(self) -> bool:
        """Return whether this Article belongs to the active output tree."""
        return self._include_in_parent

    def __str__(self):
        return self.dump_text(
            True,
            (
                "#",
                " ",
            ),
        )

    def dump_text(
        self,
        dump_full: bool = False,
        title_char=(
            "\t",
            "",
        ),
    ) -> str:
        out = (
            f"{title_char[0] * (self.level + 1)}"
            f"{title_char[1]}"
            f"{self.title} : {self.subtitle}\r\n"
        )

        if dump_full:
            for tag in self.tab_tag:
                out += str(tag)

            out += "\n"

        return out

    def dump(self) -> List[Dict]:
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


class Division:
    """Represent one FORMEX legal division and its active descendants."""

    def __init__(
        self,
        soup,
        level: int = 0,
        modification_state: FormexModificationState | None = None,
    ):
        self.tab_tag: List = []
        self.title = ""
        self.subtitle = ""
        self.level = level

        self._state = (
            modification_state
            or FormexModificationState()
        )

        entered_active = (
            not self._state.suppressed
        )

        for tag in soup.contents:
            if isinstance(
                tag,
                ProcessingInstruction,
            ):
                self._state.consume(tag)
                continue

            name = getattr(
                tag,
                "name",
                None,
            )

            if name == "title":
                # Traverse the title exactly once so modification PIs cannot
                # be consumed twice while reading title and subtitle.
                views = _collect_active_text_views(
                    tag,
                    self._state,
                )

                ti_p = tag.find(
                    "ti.p"
                )

                sti_p = tag.find(
                    "sti"
                )

                self.title = (
                    views.get(
                        id(ti_p),
                        "",
                    )
                    if ti_p is not None
                    else views.get(
                        id(tag),
                        "",
                    )
                )

                if sti_p is not None:
                    p = sti_p.find(
                        "p"
                    )

                    self.subtitle = (
                        views.get(
                            id(p),
                            "",
                        )
                        if p is not None
                        else views.get(
                            id(sti_p),
                            "",
                        )
                    )

                continue

            if name == "article":
                article = Article(
                    tag,
                    level + 1,
                    modification_state=self._state,
                )

                if article.include_in_parent:
                    self.tab_tag.append(
                        article
                    )

                continue

            if name == "division":
                division = Division(
                    tag,
                    level + 1,
                    modification_state=self._state,
                )

                if division.include_in_parent:
                    self.tab_tag.append(
                        division
                    )

                continue

            # The current EKB corpus contract ignores other structures at this
            # level. We nevertheless consume their PIs so that a modification
            # scope crossing the element boundary remains synchronized.
            _consume_processing_instructions(
                tag,
                self._state,
            )

        self._include_in_parent = (
            entered_active
            or bool(self.tab_tag)
        )

    @property
    def include_in_parent(self) -> bool:
        """Return whether this Division belongs to the active output tree."""
        return self._include_in_parent

    def dump(self) -> List[Dict]:
        out = []

        for tag in self.tab_tag:
            for sub_dict in tag.dump():
                sub_dict[
                    "metadata"
                ][
                    f"level {self.level + 1}"
                ] = (
                    f"{self.title} : "
                    f"{self.subtitle}"
                ).strip(" :")

                out.append(
                    sub_dict
                )

        return out

    def dump_text(
        self,
        dump_full: bool = False,
        title_char=(
            "\t",
            "",
        ),
    ) -> str:
        out = (
            f"{title_char[0] * (self.level + 1)}"
            f"{title_char[1]}"
            f"{self.title} : {self.subtitle}\r\n"
        )

        for tag in self.tab_tag:
            out += tag.dump_text(
                dump_full,
                title_char,
            )

        return out

class Annex:
    def __init__(self, soup, level: int = 0, index: int = 1):
        self.level = level
        self.title = ""
        self.art_num = soup.attrs.get("identifier", f"ANNEX_{index}")
        self.tab_tag = []

        for tag in soup.contents:
            name = getattr(tag, "name", None)
            if name in {"title", "ti.ann"}:
                self.title = normalize("NFKD", tag.get_text(" ", strip=True))
            elif not isinstance(tag, ProcessingInstruction):
                self.tab_tag.append(GenericTag(tag, level))

    def __str__(self):
        return self.dump_text(True, ("#", " "))

    def dump_text(self, dump_full=False, title_char=("\t", "")):
        out = (
            f"{title_char[0] * (self.level + 1)}"
            f"{title_char[1]}{self.title or self.art_num}\r\n"
        )
        if dump_full:
            for tag in self.tab_tag:
                out += str(tag)
            out += "\n"
        return out

    def dump(self):
        text = str(self)
        return [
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


class PreambleBlock:
    def __init__(self, soup, source_file=""):
        self.text = soup.get_text(separator="\n", strip=True)
        self.label = f"PREAMBLE:{source_file}" if source_file else "PREAMBLE"

    def dump(self):
        return [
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

    def dump_text(self, dump_full=False, title_char=("\t", "")):
        return self.text + "\n" if dump_full else f"{self.label} : Preamble\n"


class RegDocument:
    """Represent a FORMEX legal document using active consolidated content."""

    def __init__(
        self,
        soup,
        source_file="",
    ):
        self.tab_division = []
        self.source_file = source_file

        title_tag = soup.find(
            "title"
        )

        self.doc_title = (
            str(
                GenericTag(
                    title_tag
                )
            ).replace(
                "\r\n",
                " ",
            )
            if title_tag
            else ""
        )

        celex_tag = soup.find(
            "no.celex"
        )

        self.doc_celex = (
            str(
                GenericTag(
                    celex_tag
                )
            ).strip()
            if celex_tag
            else ""
        )

        oj_tag = soup.find(
            "no.oj"
        )

        self.doc_oj = (
            str(
                GenericTag(
                    oj_tag
                )
            ).strip()
            if oj_tag
            else ""
        )

        # One shared state is used for the entire legal body. This is critical:
        # a FORMEX modification scope may cross XML element boundaries.
        legal_soup = soup.find(
            "enacting.terms"
        )

        if legal_soup is not None:
            legal_state = (
                FormexModificationState()
            )

            for tag in legal_soup.contents:
                if isinstance(
                    tag,
                    ProcessingInstruction,
                ):
                    legal_state.consume(
                        tag
                    )
                    continue

                name = getattr(
                    tag,
                    "name",
                    None,
                )

                if name == "division":
                    division = Division(
                        tag,
                        modification_state=legal_state,
                    )

                    if division.include_in_parent:
                        self.tab_division.append(
                            division
                        )

                    continue

                if name == "article":
                    article = Article(
                        tag,
                        modification_state=legal_state,
                    )

                    if article.include_in_parent:
                        self.tab_division.append(
                            article
                        )

                    continue

                # Even ignored top-level nodes may contain processing
                # instructions that affect following legal content.
                _consume_processing_instructions(
                    tag,
                    legal_state,
                )

            # Fail closed instead of silently publishing an uncertain
            # consolidation when FORMEX modification frames are inconsistent.
            legal_state.validate_complete(
                scope=(
                    f"ENACTING.TERMS in "
                    f"{source_file}"
                    if source_file
                    else "ENACTING.TERMS"
                )
            )

        # Existing Annex behaviour intentionally preserved.
        for index, ann_tag in enumerate(
            soup.find_all(
                "annex"
            ),
            start=1,
        ):
            self.tab_division.append(
                Annex(
                    ann_tag,
                    index=index,
                )
            )

        # Existing preamble behaviour intentionally preserved.
        preamble = (
            soup.find(
                "preamble"
            )
            or soup.find(
                "gr.consid"
            )
        )

        if preamble:
            self.tab_division.insert(
                0,
                PreambleBlock(
                    preamble,
                    source_file,
                ),
            )

    def dump(self) -> List[Dict]:
        out = []

        for tag in self.tab_division:
            for sub_dict in tag.dump():
                sub_dict[
                    "metadata"
                ][
                    "no.oj"
                ] = self.doc_oj

                sub_dict[
                    "metadata"
                ][
                    "celex"
                ] = self.doc_celex

                sub_dict[
                    "metadata"
                ][
                    "document"
                ] = self.doc_title

                sub_dict[
                    "metadata"
                ][
                    "source"
                ] = self.source_file

                out.append(
                    sub_dict
                )

        return out

    def dump_text(
        self,
        dump_full=False,
        title_char=(
            "\t",
            "",
        ),
    ):
        out = ""

        for tag in self.tab_division:
            out += tag.dump_text(
                dump_full,
                title_char,
            )

        return out

def _get_title_section(value: str, sep: str = " : ") -> str:
    return str(value).split(sep)[0]


def _get_doc_name(value: str) -> str:
    matches = re.findall(r"\b(\d+)/(\d+)\b", str(value))
    return "/".join(matches[0]) if matches else str(value)


def _identity(value: str) -> str:
    return str(value)


_KEY_PROCESSORS: Dict[str, Callable[[str], str]] = {
    "Article_number": _get_title_section,
    "Article_Title": _get_title_section,
    "level 5": _get_title_section,
    "level 4": _get_title_section,
    "level 3": _get_title_section,
    "level 2": _get_title_section,
    "level 1": _get_title_section,
    "no.oj": _identity,
    "celex": _identity,
    "document": _get_doc_name,
    "source": _get_title_section,
}


def create_id_core(key: str, value: str) -> str:
    return _KEY_PROCESSORS.get(key, _identity)(value)


def create_id(metadata: Dict[str, str], sep: str = " > ") -> str:
    components = [
        create_id_core(key, value)
        for key, value in metadata.items()
        if value not in (None, "")
    ]
    components.reverse()
    return sep.join(components)


def from_xml_to_json(
    mydir: str | Path,
    myinputs: str,
    mytype: str = "xml",
) -> List[Dict]:
    base_path = Path(mydir) / myinputs / mytype
    if not base_path.exists():
        raise FileNotFoundError(f"Chemin introuvable : {base_path}")

    xml_files = sorted(base_path.glob("*.xml"))
    if not xml_files:
        print(f"[xml_parser] Aucun XML dans {base_path}")
        return []

    list_dict = []
    list_doc = []

    for file_path in xml_files:
        try:
            xml_content = file_path.read_text(encoding="utf-8")
            # Le parser HTML lxml préserve le comportement historique du code
            # Formex (noms de balises normalisés en minuscules).
            soup = BeautifulSoup(xml_content, "lxml")
            doc = RegDocument(soup, source_file=file_path.name)
            list_dict.extend(doc.dump())
            list_doc.append(doc)
        except Exception as exc:
            print(f"[xml_parser] Erreur {file_path.name} : {exc}")

    processed = []
    for item in list_dict:
        metadata = dict(item["metadata"])

        # Fallback : le dossier est le CELEX dans la version adaptée.
        if not str(metadata.get("celex", "")).strip():
            metadata["celex"] = myinputs

        metadata = {"id": create_id(metadata), **metadata}
        processed.append({**item, "metadata": metadata})

    json_dir = Path(mydir) / myinputs / "json"
    txt_dir = Path(mydir) / myinputs / "txt"
    json_dir.mkdir(parents=True, exist_ok=True)
    txt_dir.mkdir(parents=True, exist_ok=True)

    json_path = json_dir / f"{myinputs}.json"
    json_path.write_text(
        json.dumps(processed, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    short_path = txt_dir / f"{myinputs}_short.txt"
    long_path = txt_dir / f"{myinputs}_long.txt"

    short_path.write_text(
        "".join(doc.dump_text() for doc in list_doc),
        encoding="utf-8",
    )
    long_path.write_text(
        "".join(doc.dump_text(True, ("#", " ")) for doc in list_doc),
        encoding="utf-8",
    )

    print(f"[xml_parser] {myinputs} -> {len(processed)} élément(s)")
    return processed


def from_xml_to_json_safe(data_path: str | Path, regulation_id: str) -> bool:
    try:
        from_xml_to_json(data_path, regulation_id)
        return True
    except Exception as exc:
        print(f"[xml_parser] Échec {regulation_id} : {exc}")
        return False


def process_all_regulations_parallel(
    data_path: str | Path,
    regulation_ids: Optional[List[str]] = None,
    n_jobs: int = config.N_JOBS,
    verbose: int = config.JOBLIB_VERBOSE,
) -> Dict[str, bool]:
    data_path = Path(data_path)

    if regulation_ids is None:
        regulation_ids = sorted(
            d.name for d in data_path.iterdir() if d.is_dir()
        ) if data_path.exists() else []

    results = Parallel(n_jobs=n_jobs, verbose=verbose)(
        delayed(from_xml_to_json_safe)(data_path, reg_id)
        for reg_id in regulation_ids
    )

    return dict(zip(regulation_ids, results))


def run() -> Dict[str, bool]:
    data_path = config.DATA_PATH / config.INPUTS_FOLDER
    return process_all_regulations_parallel(data_path)
