"""Internal legal-address parsing for EKB regulatory documents.

This module resolves references to subdivisions *within* a legal act.

It is deliberately separate from ``modules.legal_references``:

- ``legal_references`` resolves references between legal acts
  (for example CRR -> EMIR);
- ``legal_addresses`` resolves references between subdivisions
  (for example Article 100 -> Article 92(1)(a)).

Design principles
-----------------
1. Prefer compound legal phrases over isolated tokens.
2. Suppress overlapping lower-priority matches.
3. Never turn a Stage3 Markdown Article heading into a graph edge.
4. Mark references bound to another act as ``EXTERNAL_ACT``.
5. Leave ambiguous deictic references ``UNRESOLVED`` instead of guessing.
6. Preserve exact occurrence provenance and character spans.
7. Keep extraction deterministic and network-free.

The first production scope intentionally implements only the contract proven by
P1-03A/P1-03B. More complex antecedent resolution (for example ``that Article``
with discourse context) belongs to a later, separately tested extension.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable, List, Optional, Sequence, Tuple

from modules import legal_references


RESOLVED = "RESOLVED"
EXTERNAL_ACT = "EXTERNAL_ACT"
UNRESOLVED = "UNRESOLVED"


# ---------------------------------------------------------------------------
# Public data model
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LegalAddress:
    """Canonical structured address of one legal subdivision.

    Only fields that are known with confidence are populated.  For example:

    ``Article 92(1)(a)`` becomes::

        LegalAddress(
            article="92",
            paragraph="1",
            point="a",
        )

    A relative point such as ``point (h)`` in source Article 100 becomes::

        LegalAddress(
            article="100",
            point="h",
        )
    """

    article: Optional[str] = None
    paragraph: Optional[str] = None
    subparagraph: Optional[str] = None
    point: Optional[str] = None
    subpoint: Optional[str] = None
    part: Optional[str] = None
    title: Optional[str] = None
    chapter: Optional[str] = None
    section: Optional[str] = None
    subsection: Optional[str] = None
    annex: Optional[str] = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "article",
            _normalize_article_label(
                self.article
            ),
        )

        object.__setattr__(
            self,
            "paragraph",
            _normalize_simple_token(
                self.paragraph
            ),
        )

        object.__setattr__(
            self,
            "subparagraph",
            _normalize_simple_token(
                self.subparagraph
            ),
        )

        object.__setattr__(
            self,
            "point",
            _normalize_point_token(
                self.point
            ),
        )

        object.__setattr__(
            self,
            "subpoint",
            _normalize_point_token(
                self.subpoint
            ),
        )

        for field_name in (
            "part",
            "title",
            "chapter",
            "section",
            "subsection",
            "annex",
        ):
            value = getattr(
                self,
                field_name,
            )

            object.__setattr__(
                self,
                field_name,
                _normalize_simple_token(
                    value
                ),
            )

    @property
    def canonical_id(self) -> str:
        """Return a stable human-readable canonical address identifier."""
        parts = []

        if self.article is not None:
            parts.append(
                f"article={self.article}"
            )

        if self.paragraph is not None:
            parts.append(
                f"paragraph={self.paragraph}"
            )

        if self.subparagraph is not None:
            parts.append(
                f"subparagraph={self.subparagraph}"
            )

        if self.point is not None:
            parts.append(
                f"point={self.point}"
            )

        if self.subpoint is not None:
            parts.append(
                f"subpoint={self.subpoint}"
            )

        for field_name in (
            "part",
            "title",
            "chapter",
            "section",
            "subsection",
            "annex",
        ):
            value = getattr(
                self,
                field_name,
            )

            if value is not None:
                parts.append(
                    f"{field_name}={value}"
                )

        return "/".join(
            parts
        )

    def as_dict(self) -> dict:
        """Return a JSON-serializable address representation."""
        return {
            "article":
                self.article,

            "paragraph":
                self.paragraph,

            "subparagraph":
                self.subparagraph,

            "point":
                self.point,

            "subpoint":
                self.subpoint,

            "part":
                self.part,

            "title":
                self.title,

            "chapter":
                self.chapter,

            "section":
                self.section,

            "subsection":
                self.subsection,

            "annex":
                self.annex,

            "canonical_id":
                self.canonical_id,
        }


@dataclass(frozen=True, slots=True)
class InternalReferenceOccurrence:
    """One internal-reference phrase with exact source provenance."""

    source_celex: str
    source_article: str
    matched_text: str
    char_start: int
    char_end: int
    resolution_status: str
    targets: Tuple[LegalAddress, ...] = ()
    reference_kind: str = ""
    detection_pattern: str = ""
    external_act_text: str = ""
    effective_scope_celex: str = ""
    external_target_celex: str = ""

    def __post_init__(self) -> None:
        start = int(
            self.char_start
        )

        end = int(
            self.char_end
        )

        if start < 0:
            raise ValueError(
                f"char_start must be non-negative: {start}"
            )

        if end <= start:
            raise ValueError(
                f"char_end must be greater than char_start: {start}, {end}"
            )

        status = str(
            self.resolution_status
        ).strip().upper()

        if status not in {
            RESOLVED,
            EXTERNAL_ACT,
            UNRESOLVED,
        }:
            raise ValueError(
                f"Unsupported resolution status: {self.resolution_status!r}"
            )

        object.__setattr__(
            self,
            "char_start",
            start,
        )

        object.__setattr__(
            self,
            "char_end",
            end,
        )

        object.__setattr__(
            self,
            "source_celex",
            str(
                self.source_celex or ""
            ).strip(),
        )

        object.__setattr__(
            self,
            "source_article",
            _normalize_article_label(
                self.source_article
            )
            or "",
        )

        object.__setattr__(
            self,
            "resolution_status",
            status,
        )

        object.__setattr__(
            self,
            "targets",
            tuple(
                self.targets
            ),
        )

        object.__setattr__(
            self,
            "reference_kind",
            str(
                self.reference_kind or ""
            ).strip(),
        )

        object.__setattr__(
            self,
            "detection_pattern",
            str(
                self.detection_pattern or ""
            ).strip(),
        )

        object.__setattr__(
            self,
            "external_act_text",
            str(
                self.external_act_text or ""
            ).strip(),
        )

        object.__setattr__(
            self,
            "effective_scope_celex",
            str(
                self.effective_scope_celex or ""
            ).strip().upper(),
        )

        object.__setattr__(
            self,
            "external_target_celex",
            _canonical_scope_celex(
                str(
                    self.external_target_celex or ""
                )
            ),
        )

    def as_dict(self) -> dict:
        """Return a JSON-serializable occurrence representation."""
        data = {
            "source_celex":
                self.source_celex,

            "source_article":
                self.source_article,

            "matched_text":
                self.matched_text,

            "char_start":
                self.char_start,

            "char_end":
                self.char_end,

            "resolution_status":
                self.resolution_status,

            "targets":
                [
                    target.as_dict()
                    for target in self.targets
                ],

            "reference_kind":
                self.reference_kind,

            "detection_pattern":
                self.detection_pattern,

            "external_act_text":
                self.external_act_text,
        }

        if self.effective_scope_celex:
            data["effective_scope_celex"] = (
                self.effective_scope_celex
            )

        if self.external_target_celex:
            data["external_target_celex"] = (
                self.external_target_celex
            )

        return data


# ---------------------------------------------------------------------------
# Private candidate model and normalization helpers
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Candidate:
    occurrence: InternalReferenceOccurrence
    priority: int


def _normalize_simple_token(
    value: Optional[str],
) -> Optional[str]:
    """Normalize a generic address token without inventing structure."""
    if value is None:
        return None

    text = str(
        value
    ).strip()

    if not text:
        return None

    if (
        text.startswith("(")
        and text.endswith(")")
        and len(
            text
        )
        >= 3
    ):
        text = text[
            1:-1
        ].strip()

    return (
        text
        if text
        else None
    )


def _normalize_article_label(
    value: Optional[str],
) -> Optional[str]:
    """Normalize Article labels such as ``006`` -> ``6`` and ``092A`` -> ``92A``."""
    token = _normalize_simple_token(
        value
    )

    if token is None:
        return None

    match = re.fullmatch(
        r"(?P<number>\d+)(?P<suffix>[A-Za-z]*)",
        token,
    )

    if not match:
        return token

    number = str(
        int(
            match.group(
                "number"
            )
        )
    )

    suffix = match.group(
        "suffix"
    ).upper()

    return (
        number
        + suffix
    )


def _normalize_point_token(
    value: Optional[str],
) -> Optional[str]:
    """Normalize point/subpoint labels to lower-case canonical form."""
    token = _normalize_simple_token(
        value
    )

    if token is None:
        return None

    return token.casefold()


# ---------------------------------------------------------------------------
# Grammar primitives
# ---------------------------------------------------------------------------


_ARTICLE_TOKEN = (
    r"\d+[A-Za-z]*"
    r"(?:\(\d+[A-Za-z]*\))?"
    r"(?:\([A-Za-z]+\))?"
    r"(?:\([ivxlcdmIVXLCDM]+\))?"
)

_PARAGRAPH_TOKEN = r"\(?\d+[A-Za-z]*\)?"
_POINT_TOKEN = r"\([A-Za-z0-9ivxlcdmIVXLCDM]+\)"

_LIST_SEPARATOR = r"(?:\s*,\s*|\s+and\s+|\s+or\s+)"
_RANGE_SEPARATOR = r"\s+to\s+"


_MARKDOWN_HEADING_RE = re.compile(
    r"^\s*#{1,6}[ \t]+Article[ \t]+\d+[A-Za-z]*[^\r\n]*(?:\r?\n|$)",
    re.IGNORECASE,
)


# External nested phrase, e.g.
# point (5) of Article 3(1) of Directive (EU) 2019/2034
_EXTERNAL_NESTED_RE = re.compile(
    rf"""
    \b
    (?P<lower_kind>point|paragraph)
    \s+
    (?P<lower_value>
        {_POINT_TOKEN}
        |
        {_PARAGRAPH_TOKEN}
    )
    \s+
    of
    \s+
    Article
    \s+
    (?P<article>{_ARTICLE_TOKEN})
    \s+
    of
    \s+
    (?P<act>
        (?P<act_type>Regulation|Directive|Decision)
        \b
        [^.;:\n]{{0,90}}?
        \d{{2,4}}
        \s*/\s*
        \d{{1,6}}
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


# Direct Article/list/range attached to another act.
_EXTERNAL_ARTICLE_RE = re.compile(
    rf"""
    \b
    (?P<label>Article|Articles)
    \s+
    (?P<addresses>
        {_ARTICLE_TOKEN}
        (?:
            (?:
                {_LIST_SEPARATOR}
                |
                {_RANGE_SEPARATOR}
            )
            {_ARTICLE_TOKEN}
        )*
    )
    \s+
    of
    \s+
    (?P<act>
        (?P<act_type>Regulation|Directive|Decision)
        \b
        [^.;:\n]{{0,90}}?
        \d{{2,4}}
        \s*/\s*
        \d{{1,6}}
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


_PARAGRAPH_THIS_ARTICLE_RE = re.compile(
    rf"""
    \b
    (?P<label>paragraph|paragraphs)
    \s+
    (?P<values>
        {_PARAGRAPH_TOKEN}
        (?:
            (?:
                {_LIST_SEPARATOR}
                |
                {_RANGE_SEPARATOR}
            )
            {_PARAGRAPH_TOKEN}
        )*
    )
    \s+
    of
    \s+
    this
    \s+
    Article
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)




_PARAGRAPH_IMPLICIT_CURRENT_RE = re.compile(
    rf"""
    \b
    paragraphs
    \s+
    (?P<values>
        {_PARAGRAPH_TOKEN}
        (?:
            (?:
                {_LIST_SEPARATOR}
                |
                {_RANGE_SEPARATOR}
            )
            {_PARAGRAPH_TOKEN}
        )+
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


_IMMEDIATE_OF_QUALIFIER_RE = re.compile(
    r"^\s+of\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# P1-03I9 - safe internal subparagraph grammar
# ---------------------------------------------------------------------------

_SUBPARAGRAPH_ORDINAL_WORD = (
    r"first|second|third|fourth|fifth|sixth|seventh|"
    r"eighth|ninth|tenth|eleventh|twelfth|last|penultimate"
)

_SUBPARAGRAPH_ORDINAL_NUMBER = {
    "first": "1",
    "second": "2",
    "third": "3",
    "fourth": "4",
    "fifth": "5",
    "sixth": "6",
    "seventh": "7",
    "eighth": "8",
    "ninth": "9",
    "tenth": "10",
    "eleventh": "11",
    "twelfth": "12",
}

_SUBPARAGRAPH_POINT_TOKEN = (
    r"\([A-Za-z0-9ivxlcdmIVXLCDM]+\)"
    r"(?:\([A-Za-z0-9ivxlcdmIVXLCDM]+\))?"
)

_SUBPARAGRAPH_POINT_EXPR = (
    rf"{_SUBPARAGRAPH_POINT_TOKEN}"
    rf"(?:"
    rf"\s*(?:,|and|or|to|–|—|-)\s*"
    rf"{_SUBPARAGRAPH_POINT_TOKEN}"
    rf")*"
)

_SUBPARAGRAPH_ORDINAL_RE = re.compile(
    rf"""
    \b
    (?:
        the
        \s+
    )?
    (?P<ordinal>{_SUBPARAGRAPH_ORDINAL_WORD})
    \s+
    subparagraph
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

# P1-03I9G - reconciled explicit plural subparagraph forms.
#
# These are intentionally narrow. I9D2/I9E/I9F proved exactly two
# missing explicit forms in the CRR corpus:
#
#   first and second subparagraphs of this paragraph
#   first two subparagraphs of this paragraph
#
# Do not broaden this grammar here to generic plurals, last/penultimate,
# or inferred ranges without a separate inventory + RED contract.

_SUBPARAGRAPH_COORDINATED_THIS_PARAGRAPH_RE = re.compile(
    rf"""
    \b
    (?:
        the
        \s+
    )?
    (?P<ordinal1>{_SUBPARAGRAPH_ORDINAL_WORD})
    \s+
    and
    \s+
    (?P<ordinal2>{_SUBPARAGRAPH_ORDINAL_WORD})
    \s+
    subparagraphs
    \s+
    of
    \s+
    this
    \s+
    paragraph
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

_SUBPARAGRAPH_FIRST_TWO_THIS_PARAGRAPH_RE = re.compile(
    r"""
    \b
    (?:
        the
        \s+
    )?
    first
    \s+
    two
    \s+
    subparagraphs
    \s+
    of
    \s+
    this
    \s+
    paragraph
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)


_SUBPARAGRAPH_BACKWARD_ARTICLE_RE = re.compile(
    r"""
    Article
    \s+
    (?P<article>\d+[A-Za-z]*)
    (?:
        \(
            (?P<paragraph>\d+[A-Za-z]*)
        \)
    )?
    \s*
    ,
    \s*
    $
    """,
    re.IGNORECASE | re.VERBOSE,
)

_SUBPARAGRAPH_BACKWARD_PARAGRAPH_RE = re.compile(
    r"""
    paragraph
    \s+
    (?P<paragraph>\d+[A-Za-z]*)
    \s*
    ,
    \s*
    $
    """,
    re.IGNORECASE | re.VERBOSE,
)

_SUBPARAGRAPH_FORWARD_PARAGRAPH_RE = re.compile(
    r"""
    ^
    \s+
    of
    \s+
    paragraph
    \s+
    (?P<paragraph>\d+[A-Za-z]*)
    (?:
        \s+
        of
        \s+
        (?:
            (?P<this_article>this\s+Article)
            |
            (?P<that_article>that\s+Article)
            |
            Article
            \s+
            (?P<article>\d+[A-Za-z]*)
        )
    )?
    """,
    re.IGNORECASE | re.VERBOSE,
)

_SUBPARAGRAPH_FORWARD_THIS_PARAGRAPH_RE = re.compile(
    r"^\s+of\s+this\s+paragraph\b",
    re.IGNORECASE,
)

_SUBPARAGRAPH_FORWARD_ARTICLE_RE = re.compile(
    r"""
    ^
    \s+
    of
    \s+
    Article
    \s+
    (?P<article>\d+[A-Za-z]*)
    (?:
        \(
            (?P<paragraph>\d+[A-Za-z]*)
        \)
    )?
    """,
    re.IGNORECASE | re.VERBOSE,
)

_SUBPARAGRAPH_FORWARD_THIS_ARTICLE_RE = re.compile(
    r"^\s+of\s+this\s+Article\b",
    re.IGNORECASE,
)

_SUBPARAGRAPH_FORWARD_THAT_ARTICLE_RE = re.compile(
    r"^\s+of\s+that\s+Article\b",
    re.IGNORECASE,
)

_SUBPARAGRAPH_POINT_BEFORE_RE = re.compile(
    rf"""
    points?
    \s+
    (?P<points>{_SUBPARAGRAPH_POINT_EXPR})
    \s+
    of
    \s+
    (?:
        the
        \s+
    )?
    $
    """,
    re.IGNORECASE | re.VERBOSE,
)

_SUBPARAGRAPH_POINT_AFTER_RE = re.compile(
    rf"""
    ^
    \s*
    ,
    \s*
    points?
    \s+
    (?P<points>{_SUBPARAGRAPH_POINT_EXPR})
    """,
    re.IGNORECASE | re.VERBOSE,
)

_SUBPARAGRAPH_DIRECT_EXTERNAL_AFTER_RE = re.compile(
    rf"""
    ^
    \s*
    (?:
        ,
        \s*
        points?
        \s+
        {_SUBPARAGRAPH_POINT_EXPR}
    )?
    \s*
    ,
    ?
    \s*
    of
    \s+
    (?:Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

_SUBPARAGRAPH_PARAGRAPH_START_RE = re.compile(
    r"""
    (?:
        ^
        |
        [\r\n]
        |
        [.!?;:]
        \s+
    )
    \s*
    [\'"\u2018\u2019\u201c\u201d]?
    \s*
    (?P<label>\d{1,2}[A-Za-z]?)
    \.
    \s+
    (?=[A-Z])
    """,
    re.VERBOSE | re.MULTILINE,
)

_SUBPARAGRAPH_POINT_ATOM_RE = re.compile(
    r"\(([A-Za-z0-9ivxlcdmIVXLCDM]+)\)",
)

_POINT_OF_ARTICLE_RE = re.compile(
    rf"""
    \b
    point
    \s+
    (?P<point>{_POINT_TOKEN})
    \s+
    of
    \s+
    Article
    \s+
    (?P<article>{_ARTICLE_TOKEN})
    (?![A-Za-z0-9(])
    """,
    re.IGNORECASE | re.VERBOSE,
)


_POINT_LIST_OR_RANGE_RE = re.compile(
    rf"""
    \b
    (?P<label>point|points)
    \s+
    (?P<values>
        {_POINT_TOKEN}
        (?:
            (?:
                {_LIST_SEPARATOR}
                |
                {_RANGE_SEPARATOR}
            )
            {_POINT_TOKEN}
        )*
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


_ARTICLE_LIST_OR_RANGE_RE = re.compile(
    rf"""
    \b
    (?P<label>Article|Articles)
    \s+
    (?P<values>
        {_ARTICLE_TOKEN}
        (?:
            (?:
                {_LIST_SEPARATOR}
                |
                {_RANGE_SEPARATOR}
            )
            {_ARTICLE_TOKEN}
        )*
    )
    (?![A-Za-z0-9(])
    """,
    re.IGNORECASE | re.VERBOSE,
)


_THIS_ARTICLE_RE = re.compile(
    r"\bthis\s+Article\b",
    re.IGNORECASE,
)


_THAT_ARTICLE_RE = re.compile(
    r"\bthat\s+Article\b",
    re.IGNORECASE,
)


# P1-03F2 phrase-level external-scope grammar.
#
# These patterns do not create occurrences. They only bind already-selected
# occurrences to an independently proven external act.
_PHRASE_ARTICLE_TOKEN = (
    r"\d+[A-Za-z]*"
    r"(?:\(\d+[A-Za-z]*\))?"
    r"(?:\([A-Za-z]+\))?"
    r"(?:\([ivxlcdmIVXLCDM]+\))?"
)


_PRONOMINAL_EXTERNAL_ARTICLE_RE = re.compile(
    rf"""
    \b
    Articles?
    \s+
    {_PHRASE_ARTICLE_TOKEN}
    (?:
        (?:
            \s*,\s*
            |
            \s+and\s+
            |
            \s+or\s+
            |
            \s+to\s+
        )
        {_PHRASE_ARTICLE_TOKEN}
    )*
    \s+
    of
    \s+
    that
    \s+
    (?P<act_type>Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)


_PRONOMINAL_EXTERNAL_NESTED_RE = re.compile(
    rf"""
    \b
    (?:
        point
        \s+
        \([^)]+\)
        |
        paragraph
        \s+
        \(?\d+[A-Za-z]?\)?
    )
    \s+
    of
    \s+
    Article
    \s+
    {_PHRASE_ARTICLE_TOKEN}
    \s+
    of
    \s+
    that
    \s+
    (?P<act_type>Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)


_COORDINATED_EXTERNAL_RE = re.compile(
    r"""
    \b
    Article
    \s+
    (?P<first>\d+[A-Za-z]*(?:\([^)]+\))*)
    \s+
    (?:and|or)
    \s+
    (?:
        point\s+\([^)]+\)\s+of\s+
    )?
    Article
    \s+
    (?P<second>\d+[A-Za-z]*(?:\([^)]+\))*)
    \s*
    (?:
        ,
        [^.;]{0,100}?
    )?
    \s+
    of
    \s+
    (?P<act_type>Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)


_EXTERNAL_ACT_TYPE_RE = re.compile(
    r"\b(Regulation|Directive|Decision)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Address parsing and list/range expansion
# ---------------------------------------------------------------------------


def _parse_article_token(
    token: str,
) -> LegalAddress:
    """Parse one Article token into canonical address components."""
    text = str(
        token
    ).strip()

    match = re.fullmatch(
        r"""
        (?P<article>\d+[A-Za-z]*)
        (?P<groups>
            (?:\([^)]+\))*
        )
        """,
        text,
        re.VERBOSE,
    )

    if match is None:
        return LegalAddress(
            article=text
        )

    article = match.group(
        "article"
    )

    groups = re.findall(
        r"\(([^)]+)\)",
        match.group(
            "groups"
        ),
    )

    paragraph = (
        groups[
            0
        ]
        if len(
            groups
        )
        >= 1
        else None
    )

    point = (
        groups[
            1
        ]
        if len(
            groups
        )
        >= 2
        else None
    )

    subpoint = (
        groups[
            2
        ]
        if len(
            groups
        )
        >= 3
        else None
    )

    return LegalAddress(
        article=article,
        paragraph=paragraph,
        point=point,
        subpoint=subpoint,
    )


def _extract_article_tokens(
    text: str,
) -> List[str]:
    """Extract Article tokens from a list/range body."""
    return re.findall(
        _ARTICLE_TOKEN,
        text,
        flags=re.IGNORECASE,
    )


def _extract_paragraph_tokens(
    text: str,
) -> List[str]:
    """Extract paragraph tokens from a list/range body."""
    return re.findall(
        _PARAGRAPH_TOKEN,
        text,
        flags=re.IGNORECASE,
    )


def _extract_point_tokens(
    text: str,
) -> List[str]:
    """Extract point tokens from a list/range body."""
    return re.findall(
        _POINT_TOKEN,
        text,
        flags=re.IGNORECASE,
    )


def _expand_integer_range(
    start: str,
    end: str,
) -> Optional[List[str]]:
    """Expand an inclusive integer range when both bounds are plain integers."""
    if not (
        re.fullmatch(
            r"\d+",
            start,
        )
        and re.fullmatch(
            r"\d+",
            end,
        )
    ):
        return None

    first = int(
        start
    )

    last = int(
        end
    )

    if last < first:
        return None

    # Fail safely on pathological or malformed source ranges.
    if last - first > 500:
        return None

    return [
        str(
            value
        )
        for value in range(
            first,
            last + 1,
        )
    ]


def _expand_alpha_range(
    start: str,
    end: str,
) -> Optional[List[str]]:
    """Expand a simple inclusive a-z point range."""
    first = _normalize_point_token(
        start
    )

    last = _normalize_point_token(
        end
    )

    if first is None or last is None:
        return None

    if not (
        len(
            first
        )
        == 1
        and len(
            last
        )
        == 1
        and first.isalpha()
        and last.isalpha()
    ):
        return None

    first_ord = ord(
        first
    )

    last_ord = ord(
        last
    )

    if last_ord < first_ord:
        return None

    return [
        chr(
            value
        )
        for value in range(
            first_ord,
            last_ord + 1,
        )
    ]


def _expand_article_values(
    raw_values: str,
) -> Tuple[LegalAddress, ...]:
    """Expand Article list/range values into individual addresses."""
    tokens = _extract_article_tokens(
        raw_values
    )

    if not tokens:
        return ()

    if (
        re.search(
            _RANGE_SEPARATOR,
            raw_values,
            flags=re.IGNORECASE,
        )
        and len(
            tokens
        )
        == 2
    ):
        start = _parse_article_token(
            tokens[
                0
            ]
        )

        end = _parse_article_token(
            tokens[
                1
            ]
        )

        if (
            start.paragraph is None
            and start.point is None
            and start.subpoint is None
            and end.paragraph is None
            and end.point is None
            and end.subpoint is None
        ):
            expanded = _expand_integer_range(
                start.article or "",
                end.article or "",
            )

            if expanded is not None:
                return tuple(
                    LegalAddress(
                        article=value
                    )
                    for value in expanded
                )

    return tuple(
        _parse_article_token(
            token
        )
        for token in tokens
    )


def _expand_paragraph_values(
    raw_values: str,
    source_article: str,
) -> Tuple[LegalAddress, ...]:
    """Expand relative paragraph list/range values under the source Article."""
    tokens = [
        _normalize_simple_token(
            token
        )
        for token in _extract_paragraph_tokens(
            raw_values
        )
    ]

    values = [
        token
        for token in tokens
        if token is not None
    ]

    if not values:
        return ()

    if (
        re.search(
            _RANGE_SEPARATOR,
            raw_values,
            flags=re.IGNORECASE,
        )
        and len(
            values
        )
        == 2
    ):
        expanded = _expand_integer_range(
            values[
                0
            ],
            values[
                1
            ],
        )

        if expanded is not None:
            values = expanded

    return tuple(
        LegalAddress(
            article=source_article,
            paragraph=value,
        )
        for value in values
    )


def _expand_point_values(
    raw_values: str,
    source_article: str,
) -> Tuple[LegalAddress, ...]:
    """Expand relative point list/range values under the source Article."""
    values = [
        _normalize_point_token(
            token
        )
        for token in _extract_point_tokens(
            raw_values
        )
    ]

    normalized = [
        value
        for value in values
        if value is not None
    ]

    if not normalized:
        return ()

    if (
        re.search(
            _RANGE_SEPARATOR,
            raw_values,
            flags=re.IGNORECASE,
        )
        and len(
            normalized
        )
        == 2
    ):
        expanded = _expand_alpha_range(
            normalized[
                0
            ],
            normalized[
                1
            ],
        )

        if expanded is not None:
            normalized = expanded

    return tuple(
        LegalAddress(
            article=source_article,
            point=value,
        )
        for value in normalized
    )


# ---------------------------------------------------------------------------
# Candidate builders
# ---------------------------------------------------------------------------



_STRICT_STRUCTURE_RE = re.compile(
    r"""
    \b
    (?:
        Part
        \s+
        (?:
            One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|
            [IVXLCDM]+|\d+
        )
        |
        Title
        \s+
        (?:[IVXLCDM]+|\d+)
        |
        Chapter
        \s+
        \d+[A-Za-z]?
        |
        Section
        \s+
        (?:[A-Z]|\d+[A-Za-z]?)
        |
        Subsection
        \s+
        \d+[A-Za-z]?
        |
        Annex
        \s+
        (?:[IVXLCDM]+|[A-Z]|\d+[A-Za-z]?)
    )
    \b
    """,
    re.VERBOSE,
)


def _strict_structure_kind(
    matched_text: str,
) -> str:
    token = str(
        matched_text or ""
    ).strip().split(
        None,
        1,
    )[0].upper()

    if token == "SUBSECTION":
        return "SUBSECTION"

    if token in {
        "PART",
        "TITLE",
        "CHAPTER",
        "SECTION",
        "ANNEX",
    }:
        return token

    raise ValueError(
        f"Unsupported strict-structure match: {matched_text!r}"
    )


_STRICT_KIND_DEPTH = {
    "PART": 1,
    "TITLE": 2,
    "CHAPTER": 3,
    "SECTION": 4,
    "SUBSECTION": 5,
}

_STRICT_PART_WORDS = {
    "ONE": "1",
    "TWO": "2",
    "THREE": "3",
    "FOUR": "4",
    "FIVE": "5",
    "SIX": "6",
    "SEVEN": "7",
    "EIGHT": "8",
    "NINE": "9",
    "TEN": "10",
}


def _strict_roman_to_int(
    value: str,
) -> Optional[int]:
    text = str(
        value or ""
    ).strip().upper()

    if not re.fullmatch(
        r"[IVXLCDM]+",
        text,
    ):
        return None

    values = {
        "I": 1,
        "V": 5,
        "X": 10,
        "L": 50,
        "C": 100,
        "D": 500,
        "M": 1000,
    }

    total = 0
    previous = 0

    for char in reversed(
        text
    ):
        current = values[
            char
        ]

        if current < previous:
            total -= current
        else:
            total += current
            previous = current

    return total if total > 0 else None


def _strict_normalize_identifier(
    kind: str,
    value: str,
) -> str:
    text = str(
        value or ""
    ).strip().upper()

    numeric = re.fullmatch(
        r"0*(\d+)([A-Z]?)",
        text,
    )

    if numeric is not None:
        return (
            str(
                int(
                    numeric.group(1)
                )
            )
            + numeric.group(2)
        )

    if kind == "PART":
        if text in _STRICT_PART_WORDS:
            return _STRICT_PART_WORDS[
                text
            ]

        roman = _strict_roman_to_int(
            text
        )

        if roman is not None:
            return str(
                roman
            )

    return text


def _strict_match_identifier(
    matched_text: str,
    kind: str,
) -> str:
    parts = str(
        matched_text or ""
    ).strip().split(
        None,
        1,
    )

    if len(parts) != 2:
        return ""

    return _strict_normalize_identifier(
        kind,
        parts[1],
    )


def _strict_parse_context_path(
    value: object,
) -> Tuple[
    Tuple[str, str],
    ...,
]:
    text = str(
        value or ""
    ).strip()

    if not text:
        return ()

    result: List[
        Tuple[str, str]
    ] = []

    for component in text.split(
        "/"
    ):
        if "=" not in component:
            return ()

        raw_kind, raw_identifier = (
            component.split(
                "=",
                1,
            )
        )

        kind = re.sub(
            r"[^A-Za-z]",
            "",
            raw_kind,
        ).upper()

        if kind not in _STRICT_KIND_DEPTH:
            return ()

        identifier = _strict_normalize_identifier(
            kind,
            raw_identifier,
        )

        if not identifier:
            return ()

        result.append(
            (
                kind,
                identifier,
            )
        )

    return tuple(
        result
    )


def _strict_context_paths(
    structure_context: object,
) -> Tuple[
    Tuple[
        Tuple[str, str],
        ...,
    ],
    Tuple[
        Tuple[
            Tuple[str, str],
            ...,
        ],
        ...,
    ],
]:
    if not isinstance(
        structure_context,
        dict,
    ):
        return (
            (),
            (),
        )

    source_path = _strict_parse_context_path(
        structure_context.get(
            "source_path",
            "",
        )
    )

    raw_active = structure_context.get(
        "active_paths",
        (),
    )

    if isinstance(
        raw_active,
        str,
    ):
        raw_active = (
            raw_active,
        )

    active_paths: List[
        Tuple[
            Tuple[str, str],
            ...,
        ]
    ] = []

    try:
        iterator = iter(
            raw_active
        )
    except TypeError:
        iterator = iter(
            ()
        )

    for raw_path in iterator:
        parsed = _strict_parse_context_path(
            raw_path
        )

        if parsed:
            active_paths.append(
                parsed
            )

    return (
        source_path,
        tuple(
            sorted(
                set(
                    active_paths
                )
            )
        ),
    )


def _strict_connector_allows_chain(
    connector: str,
) -> bool:
    value = str(
        connector or ""
    ).replace(
        "\xa0",
        " ",
    )

    if len(value) > 40:
        return False

    if re.search(
        r"\b(?:and|or)\b",
        value,
        re.IGNORECASE,
    ):
        return False

    if re.search(
        r"[.;:!?]",
        value,
    ):
        return False

    if re.search(
        r"\n\s*\n",
        value,
    ):
        return False

    return bool(
        re.fullmatch(
            r"\s*(?:,\s*)?(?:of\s+)?\s*",
            value,
            re.IGNORECASE,
        )
    )


def _strict_segments(
    text: str,
    records: Sequence[dict],
) -> List[
    List[dict]
]:
    if not records:
        return []

    ordered = sorted(
        records,
        key=lambda row: (
            int(
                row[
                    "char_start"
                ]
            ),
            int(
                row[
                    "char_end"
                ]
            ),
        ),
    )

    segments: List[
        List[dict]
    ] = []

    current = [
        ordered[0]
    ]

    direction: Optional[
        int
    ] = None

    for row in ordered[1:]:
        previous = current[-1]

        connector = text[
            int(
                previous[
                    "char_end"
                ]
            )
            :
            int(
                row[
                    "char_start"
                ]
            )
        ]

        if not _strict_connector_allows_chain(
            connector
        ):
            segments.append(
                current
            )
            current = [
                row
            ]
            direction = None
            continue

        previous_depth = _STRICT_KIND_DEPTH.get(
            str(
                previous[
                    "kind"
                ]
            )
        )

        current_depth = _STRICT_KIND_DEPTH.get(
            str(
                row[
                    "kind"
                ]
            )
        )

        if (
            previous_depth is None
            or current_depth is None
        ):
            segments.append(
                current
            )
            current = [
                row
            ]
            direction = None
            continue

        delta = (
            current_depth
            - previous_depth
        )

        if delta == 0:
            segments.append(
                current
            )
            current = [
                row
            ]
            direction = None
            continue

        sign = 1 if delta > 0 else -1

        if direction is None:
            current.append(
                row
            )
            direction = sign
            continue

        if sign != direction:
            segments.append(
                current
            )
            current = [
                row
            ]
            direction = None
            continue

        current.append(
            row
        )

    if current:
        segments.append(
            current
        )

    return segments


def _strict_common_ancestor_score(
    candidate: Tuple[
        Tuple[str, str],
        ...,
    ],
    source_path: Tuple[
        Tuple[str, str],
        ...,
    ],
    target_depth: int,
) -> int:
    source_by_kind = {
        kind: identifier
        for kind, identifier
        in source_path
        if _STRICT_KIND_DEPTH.get(
            kind,
            999,
        )
        < target_depth
    }

    score = 0

    for kind, identifier in candidate:
        if _STRICT_KIND_DEPTH.get(
            kind,
            999,
        ) >= target_depth:
            continue

        if source_by_kind.get(
            kind
        ) == identifier:
            score += 1

    return score


def _strict_choose_candidate(
    candidates: Sequence[
        Tuple[
            Tuple[str, str],
            ...,
        ]
    ],
    source_path: Tuple[
        Tuple[str, str],
        ...,
    ],
    target_depth: int,
) -> Optional[
    Tuple[
        Tuple[str, str],
        ...,
    ]
]:
    candidate_list = sorted(
        set(
            candidates
        )
    )

    if not candidate_list:
        return None

    if len(candidate_list) == 1:
        return candidate_list[
            0
        ]

    scored = [
        (
            _strict_common_ancestor_score(
                candidate,
                source_path,
                target_depth,
            ),
            candidate,
        )
        for candidate
        in candidate_list
    ]

    maximum = max(
        score
        for score, _
        in scored
    )

    best = [
        candidate
        for score, candidate
        in scored
        if score == maximum
    ]

    if (
        maximum > 0
        and len(best) == 1
    ):
        return best[
            0
        ]

    return None


def _strict_candidates_for_segment(
    segment: Sequence[dict],
    active_paths: Sequence[
        Tuple[
            Tuple[str, str],
            ...,
        ]
    ],
) -> Tuple[
    List[
        Tuple[
            Tuple[str, str],
            ...,
        ]
    ],
    int,
]:
    kinds = {
        str(
            row[
                "kind"
            ]
        )
        for row in segment
    }

    # ANNEX is a valid strict legal-address family but is deliberately
    # outside the Stage3 active hierarchy universe. J5C3 resolves only
    # hierarchy-backed families; unsupported families fail closed here
    # and are handled by their dedicated later transition.
    if (
        not kinds
        or any(
            kind not in _STRICT_KIND_DEPTH
            for kind in kinds
        )
    ):
        return (
            [],
            0,
        )

    requirements = {
        (
            str(
                row[
                    "kind"
                ]
            ),
            str(
                row[
                    "identifier"
                ]
            ),
        )
        for row in segment
    }

    target_depth = max(
        _STRICT_KIND_DEPTH[
            kind
        ]
        for kind, _
        in requirements
    )

    candidates: List[
        Tuple[
            Tuple[str, str],
            ...,
        ]
    ] = []

    for path in active_paths:
        if not path:
            continue

        last_kind = path[
            -1
        ][0]

        if _STRICT_KIND_DEPTH.get(
            last_kind
        ) != target_depth:
            continue

        if requirements.issubset(
            set(
                path
            )
        ):
            candidates.append(
                path
            )

    return (
        candidates,
        target_depth,
    )


def _strict_path_address(
    path: Sequence[
        Tuple[str, str]
    ],
) -> LegalAddress:
    values = {
        kind.casefold():
            identifier
        for kind, identifier
        in path
    }

    return LegalAddress(
        part=values.get(
            "part"
        ),
        title=values.get(
            "title"
        ),
        chapter=values.get(
            "chapter"
        ),
        section=values.get(
            "section"
        ),
        subsection=values.get(
            "subsection"
        ),
    )


def _strict_segment_in_resolved_external_scope(
    segment: Sequence[dict],
    scopes: Sequence[object],
    *,
    source_celex: str,
) -> bool:
    canonical_source = re.sub(
        r"\s+",
        "",
        str(
            source_celex or ""
        ),
    ).upper()

    if not canonical_source:
        return False

    for row in segment:
        start = int(
            row[
                "char_start"
            ]
        )
        end = int(
            row[
                "char_end"
            ]
        )

        for scope in scopes:
            scope_start = int(
                getattr(
                    scope,
                    "char_start",
                    -1,
                )
            )
            scope_end = int(
                getattr(
                    scope,
                    "char_end",
                    -1,
                )
            )

            if not (
                scope_start
                <= start
                and end
                <= scope_end
            ):
                continue

            status = str(
                getattr(
                    scope,
                    "resolution_status",
                    "",
                )
            ).upper()

            target = re.sub(
                r"\s+",
                "",
                str(
                    getattr(
                        scope,
                        "target_celex",
                        "",
                    )
                    or ""
                ),
            ).upper()

            if (
                status == RESOLVED
                and target
                and target
                != canonical_source
            ):
                return True

    return False



def _strict_forward_parent_connector(
    connector: str,
) -> bool:
    """Recognise omitted-sibling lists governed by a following parent."""
    value = str(
        connector or ""
    ).replace(
        "\xa0",
        " ",
    )

    if len(value) > 40:
        return False

    if re.search(
        r"[.;:!?\n]",
        value,
    ):
        return False

    return bool(
        re.fullmatch(
            r"""
            \s*
            ,
            \s*
            [A-Za-z0-9]+
            \s*
            (?:
                (?:,|and|or)
                \s*
                [A-Za-z0-9]+
                \s*
            )*
            \bof
            \s+
            """,
            value,
            re.IGNORECASE | re.VERBOSE,
        )
    )


def _strict_forward_parent_resolutions(
    text: str,
    records: Sequence[dict],
    active_paths: Sequence[
        Tuple[
            Tuple[str, str],
            ...,
        ]
    ],
    source_path: Tuple[
        Tuple[str, str],
        ...,
    ],
    scopes: Sequence[object],
    *,
    source_celex: str,
) -> dict:
    """Resolve child-before-parent grammar conservatively."""
    ordered = sorted(
        records,
        key=lambda row: (
            int(
                row[
                    "char_start"
                ]
            ),
            int(
                row[
                    "char_end"
                ]
            ),
        ),
    )

    resolutions = {}

    for child, parent in zip(
        ordered,
        ordered[1:],
    ):
        child_kind = str(
            child[
                "kind"
            ]
        )
        parent_kind = str(
            parent[
                "kind"
            ]
        )

        child_depth = _STRICT_KIND_DEPTH.get(
            child_kind
        )
        parent_depth = _STRICT_KIND_DEPTH.get(
            parent_kind
        )

        if (
            child_depth is None
            or parent_depth is None
            or parent_depth >= child_depth
        ):
            continue

        connector = text[
            int(
                child[
                    "char_end"
                ]
            )
            :
            int(
                parent[
                    "char_start"
                ]
            )
        ]

        if not _strict_forward_parent_connector(
            connector
        ):
            continue

        pair = [
            child,
            parent,
        ]

        if _strict_segment_in_resolved_external_scope(
            pair,
            scopes,
            source_celex=source_celex,
        ):
            continue

        candidates, target_depth = (
            _strict_candidates_for_segment(
                pair,
                active_paths,
            )
        )

        selected = _strict_choose_candidate(
            candidates,
            source_path,
            target_depth,
        )

        if selected is None:
            continue

        resolutions[
            (
                int(
                    child[
                        "char_start"
                    ]
                ),
                int(
                    child[
                        "char_end"
                    ]
                ),
            )
        ] = selected

    return resolutions



def _strict_host_scope_override_spans(
    text: str,
    *,
    source_celex: str,
    source_article: str,
    structure_context: object,
    scopes: Sequence[object],
) -> Tuple[
    Tuple[
        int,
        int,
    ],
    ...,
]:
    """Return strict spans whose local antecedent proves the host act.

    A resolved foreign legal scope normally prevents host-act structural
    resolution.  The exception is evidence-driven: the strict segment must
    have one unique active host-hierarchy target and a trailing
    ``of that Regulation/Directive/Decision`` whose nearest explicit
    antecedent, resolved from the foreign scope's point of view, is the
    actual ``source_celex``.
    """
    canonical_source = _canonical_scope_celex(
        source_celex
    )

    if not canonical_source:
        return ()

    source_path, active_paths = (
        _strict_context_paths(
            structure_context
        )
    )

    if not active_paths:
        return ()

    matches = list(
        _STRICT_STRUCTURE_RE.finditer(
            text
        )
    )

    records: List[
        dict
    ] = []

    for match in matches:
        kind = _strict_structure_kind(
            match.group(0)
        )

        records.append(
            {
                "match":
                    match,
                "kind":
                    kind,
                "identifier":
                    _strict_match_identifier(
                        match.group(0),
                        kind,
                    ),
                "char_start":
                    match.start(),
                "char_end":
                    match.end(),
            }
        )

    override_spans = set()

    for segment in _strict_segments(
        text,
        records,
    ):
        if not segment:
            continue

        segment_start = min(
            int(
                row[
                    "char_start"
                ]
            )
            for row
            in segment
        )

        segment_end = max(
            int(
                row[
                    "char_end"
                ]
            )
            for row
            in segment
        )

        containing_foreign = []

        for scope in scopes:
            status = str(
                getattr(
                    scope,
                    "resolution_status",
                    "",
                )
            ).upper()

            target = _canonical_scope_celex(
                str(
                    getattr(
                        scope,
                        "target_celex",
                        "",
                    )
                    or ""
                )
            )

            if (
                status != RESOLVED
                or not target
                or target == canonical_source
            ):
                continue

            scope_start = int(
                getattr(
                    scope,
                    "char_start",
                    -1,
                )
            )

            scope_end = int(
                getattr(
                    scope,
                    "char_end",
                    -1,
                )
            )

            if (
                scope_start
                <= segment_start
                and segment_end
                <= scope_end
            ):
                containing_foreign.append(
                    scope
                )

        if not containing_foreign:
            continue

        scope = min(
            containing_foreign,
            key=lambda item: (
                int(
                    getattr(
                        item,
                        "char_end",
                        -1,
                    )
                )
                - int(
                    getattr(
                        item,
                        "char_start",
                        -1,
                    )
                ),
                -int(
                    getattr(
                        item,
                        "char_start",
                        -1,
                    )
                ),
            ),
        )

        candidates, target_depth = (
            _strict_candidates_for_segment(
                segment,
                active_paths,
            )
        )

        selected = _strict_choose_candidate(
            candidates,
            source_path,
            target_depth,
        )

        if selected is None:
            continue

        suffix = text[
            segment_end:
            min(
                len(
                    text
                ),
                segment_end + 120,
            )
        ]

        suffix_match = re.match(
            r"\A\s+of\s+that\s+"
            r"(?P<act_type>Regulation|Directive|Decision)\b",
            suffix,
        )

        if suffix_match is None:
            continue

        target_celex = (
            _resolve_pronominal_external_target(
                text,
                candidate_start=segment_start,
                act_type=suffix_match.group(
                    "act_type"
                ),
                source_article=source_article,
                effective_source_celex=(
                    _canonical_scope_celex(
                        str(
                            getattr(
                                scope,
                                "target_celex",
                                "",
                            )
                            or ""
                        )
                    )
                ),
            )
        )

        if (
            _canonical_scope_celex(
                target_celex
            )
            != canonical_source
        ):
            continue

        for row in segment:
            override_spans.add(
                (
                    int(
                        row[
                            "char_start"
                        ]
                    ),
                    int(
                        row[
                            "char_end"
                        ]
                    ),
                )
            )

    return tuple(
        sorted(
            override_spans
        )
    )


def _strict_structure_candidates(
    text: str,
    *,
    source_celex: str,
    source_article: str,
    structure_context: object,
    scopes: Sequence[object],
    host_scope_override_spans: Sequence[
        Tuple[
            int,
            int,
        ]
    ] = (),
) -> Iterable[_Candidate]:
    """Yield strict structural references with generic hierarchy resolution."""
    source_path, active_paths = (
        _strict_context_paths(
            structure_context
        )
    )

    host_scope_override_span_set = set(
        host_scope_override_spans
    )

    matches = list(
        _STRICT_STRUCTURE_RE.finditer(
            text
        )
    )

    records: List[
        dict
    ] = []

    for match in matches:
        kind = _strict_structure_kind(
            match.group(0)
        )

        records.append(
            {
                "match":
                    match,
                "kind":
                    kind,
                "identifier":
                    _strict_match_identifier(
                        match.group(0),
                        kind,
                    ),
                "char_start":
                    match.start(),
                "char_end":
                    match.end(),
            }
        )

    resolutions = {}

    if active_paths:
        for segment in _strict_segments(
            text,
            records,
        ):
            if _strict_segment_in_resolved_external_scope(
                segment,
                scopes,
                source_celex=source_celex,
            ):
                segment_spans = {
                    (
                        int(
                            row[
                                "char_start"
                            ]
                        ),
                        int(
                            row[
                                "char_end"
                            ]
                        ),
                    )
                    for row
                    in segment
                }

                if not segment_spans.issubset(
                    host_scope_override_span_set
                ):
                    continue

            candidates, target_depth = (
                _strict_candidates_for_segment(
                    segment,
                    active_paths,
                )
            )

            selected = _strict_choose_candidate(
                candidates,
                source_path,
                target_depth,
            )

            if selected is None:
                continue

            for row in segment:
                resolutions[
                    (
                        int(
                            row[
                                "char_start"
                            ]
                        ),
                        int(
                            row[
                                "char_end"
                            ]
                        ),
                    )
                ] = selected

        # Narrow second pass for child-before-parent grammar with omitted
        # sibling identifiers, e.g. "Section 3, 4 or 5 of Chapter 6".
        resolutions.update(
            _strict_forward_parent_resolutions(
                text,
                records,
                active_paths,
                source_path,
                scopes,
                source_celex=source_celex,
            )
        )

    for row in records:
        match = row[
            "match"
        ]

        selected_path = resolutions.get(
            (
                match.start(),
                match.end(),
            )
        )

        if selected_path is None:
            if (
                str(
                    row[
                        "kind"
                    ]
                )
                == "ANNEX"
                and str(
                    row[
                        "identifier"
                    ]
                )
            ):
                status = RESOLVED
                targets = (
                    LegalAddress(
                        annex=str(
                            row[
                                "identifier"
                            ]
                        )
                    ),
                )
            else:
                status = UNRESOLVED
                targets = ()
        else:
            status = RESOLVED
            targets = (
                _strict_path_address(
                    selected_path
                ),
            )

        yield _Candidate(
            occurrence=_occurrence(
                text=text,
                match=match,
                source_celex=source_celex,
                source_article=source_article,
                status=status,
                targets=targets,
                reference_kind=str(
                    row[
                        "kind"
                    ]
                ),
                detection_pattern="strict_structure",
            ),
            priority=10,
        )


def _occurrence(
    *,
    text: str,
    match: re.Match[str],
    source_celex: str,
    source_article: str,
    status: str,
    targets: Sequence[LegalAddress] = (),
    reference_kind: str,
    detection_pattern: str,
    external_act_text: str = "",
) -> InternalReferenceOccurrence:
    """Build one validated public occurrence from a regex match."""
    return InternalReferenceOccurrence(
        source_celex=source_celex,
        source_article=source_article,
        matched_text=text[
            match.start():
            match.end()
        ],
        char_start=match.start(),
        char_end=match.end(),
        resolution_status=status,
        targets=tuple(
            targets
        ),
        reference_kind=reference_kind,
        detection_pattern=detection_pattern,
        external_act_text=external_act_text,
    )


def _external_candidates(
    text: str,
    *,
    source_celex: str,
    source_article: str,
) -> Iterable[_Candidate]:
    """Yield compound references that are explicitly bound to another act."""
    for match in _EXTERNAL_NESTED_RE.finditer(
        text
    ):
        yield _Candidate(
            occurrence=_occurrence(
                text=text,
                match=match,
                source_celex=source_celex,
                source_article=source_article,
                status=EXTERNAL_ACT,
                targets=(),
                reference_kind="EXTERNAL_NESTED_ADDRESS",
                detection_pattern="external_nested",
                external_act_text=match.group(
                    "act"
                ),
            ),
            priority=100,
        )

    for match in _EXTERNAL_ARTICLE_RE.finditer(
        text
    ):
        yield _Candidate(
            occurrence=_occurrence(
                text=text,
                match=match,
                source_celex=source_celex,
                source_article=source_article,
                status=EXTERNAL_ACT,
                targets=(),
                reference_kind="EXTERNAL_ARTICLE_ADDRESS",
                detection_pattern="external_article",
                external_act_text=match.group(
                    "act"
                ),
            ),
            priority=95,
        )


def _paragraph_candidates(
    text: str,
    *,
    source_celex: str,
    source_article: str,
) -> Iterable[_Candidate]:
    """Yield paragraph references explicitly anchored to ``this Article``."""
    for match in _PARAGRAPH_THIS_ARTICLE_RE.finditer(
        text
    ):
        targets = _expand_paragraph_values(
            match.group(
                "values"
            ),
            source_article,
        )

        yield _Candidate(
            occurrence=_occurrence(
                text=text,
                match=match,
                source_celex=source_celex,
                source_article=source_article,
                status=RESOLVED,
                targets=targets,
                reference_kind="PARAGRAPH",
                detection_pattern="paragraph_this_article",
            ),
            priority=90,
        )




def _paragraph_implicit_candidates(
    text: str,
    *,
    source_celex: str,
    source_article: str,
) -> Iterable[_Candidate]:
    """Yield safe unqualified plural paragraph references.

    This deliberately handles only plural list/range phrases that have at
    least two paragraph values, for example::

        paragraphs 1 and 2
        paragraphs 1, 2 and 3
        paragraphs 3 to 6

    The phrase is treated as relative to ``source_article`` only when it is
    not immediately followed by an ``of ...`` qualifier.

    The qualifier guard is intentionally fail-closed.  It excludes, among
    other forms::

        paragraphs ... of this Article
        paragraphs ... of that Article
        paragraphs ... of those Articles
        paragraphs ... of Article 92
        paragraphs ... of IAS 39

    Those forms either already have a more specific resolver or require a
    separately tested antecedent/external-context rule.

    When ``source_article`` is empty the generic extraction layer converts the
    relative RESOLVED candidate to ``UNRESOLVED`` rather than inventing a
    target Article.
    """
    for match in _PARAGRAPH_IMPLICIT_CURRENT_RE.finditer(
        text
    ):
        following = text[
            match.end():
        ]

        if _IMMEDIATE_OF_QUALIFIER_RE.match(
            following
        ):
            continue

        targets = _expand_paragraph_values(
            match.group(
                "values"
            ),
            source_article,
        )

        if not targets:
            continue

        yield _Candidate(
            occurrence=_occurrence(
                text=text,
                match=match,
                source_celex=source_celex,
                source_article=source_article,
                status=RESOLVED,
                targets=targets,
                reference_kind="PARAGRAPH",
                detection_pattern="paragraph_implicit_current",
            ),
            priority=85,
        )


def _subparagraph_ordinal_number(
    raw_ordinal: str,
) -> Optional[str]:
    # Numeric ordinals are safe in the text-only production layer.
    return _SUBPARAGRAPH_ORDINAL_NUMBER.get(
        str(raw_ordinal or "").strip().casefold()
    )


def _subparagraph_containing_paragraph(
    text: str,
    position: int,
) -> Optional[str]:
    prefix = text[:max(0, int(position))]
    matches = list(
        _SUBPARAGRAPH_PARAGRAPH_START_RE.finditer(prefix)
    )
    if not matches:
        return None
    return _normalize_simple_token(matches[-1].group("label"))


def _subparagraph_point_components(
    raw_values: str,
) -> Tuple[Tuple[str, Optional[str]], ...]:
    tokens = re.findall(
        _SUBPARAGRAPH_POINT_TOKEN,
        str(raw_values or ""),
        flags=re.IGNORECASE,
    )
    result = []
    for token in tokens:
        atoms = _SUBPARAGRAPH_POINT_ATOM_RE.findall(token)
        if not atoms:
            continue
        if len(atoms) > 2:
            return ()
        point = _normalize_point_token(atoms[0])
        subpoint = (
            _normalize_point_token(atoms[1])
            if len(atoms) == 2
            else None
        )
        if point is None:
            continue
        result.append((point, subpoint))
    return tuple(result)


def _subparagraph_direct_external_after(
    text: str,
    position: int,
) -> bool:
    tail = text[
        max(0, int(position)):
        min(len(text), int(position) + 220)
    ]
    return (
        _SUBPARAGRAPH_DIRECT_EXTERNAL_AFTER_RE.match(tail)
        is not None
    )


def _subparagraph_internal_occurrence(
    *,
    text: str,
    start: int,
    end: int,
    source_celex: str,
    source_article: str,
    targets: Sequence[LegalAddress],
    reference_kind: str,
    detection_pattern: str,
) -> InternalReferenceOccurrence:
    return InternalReferenceOccurrence(
        source_celex=source_celex,
        source_article=source_article,
        matched_text=text[start:end],
        char_start=start,
        char_end=end,
        resolution_status=RESOLVED,
        targets=tuple(targets),
        reference_kind=reference_kind,
        detection_pattern=detection_pattern,
        external_act_text="",
    )


def _subparagraph_candidates(
    text: str,
    *,
    source_celex: str,
    source_article: str,
) -> Iterable[_Candidate]:
    # P1-03I9 intentionally supports only the safe internal families proven by
    # I3/I6/I7. Unqualified/deictic and directly external forms fail closed.
    #
    # P1-03I9G adds only the two explicit plural forms reconciled by
    # I9D2/I9E/I9F. They resolve to one occurrence carrying two targets.

    for plural_match in (
        _SUBPARAGRAPH_COORDINATED_THIS_PARAGRAPH_RE.finditer(
            text
        )
    ):
        ordinal1 = _subparagraph_ordinal_number(
            plural_match.group(
                "ordinal1"
            )
        )
        ordinal2 = _subparagraph_ordinal_number(
            plural_match.group(
                "ordinal2"
            )
        )

        if (
            ordinal1 is None
            or ordinal2 is None
        ):
            continue

        target_article = _normalize_article_label(
            source_article
        )
        target_paragraph = _subparagraph_containing_paragraph(
            text,
            plural_match.start(),
        )

        if not target_paragraph:
            continue

        targets = (
            LegalAddress(
                article=target_article,
                paragraph=target_paragraph,
                subparagraph=ordinal1,
            ),
            LegalAddress(
                article=target_article,
                paragraph=target_paragraph,
                subparagraph=ordinal2,
            ),
        )

        yield _Candidate(
            occurrence=_subparagraph_internal_occurrence(
                text=text,
                start=plural_match.start(),
                end=plural_match.end(),
                source_celex=source_celex,
                source_article=source_article,
                targets=targets,
                reference_kind="SUBPARAGRAPH",
                detection_pattern="subparagraph_internal",
            ),
            priority=92,
        )

    for plural_match in (
        _SUBPARAGRAPH_FIRST_TWO_THIS_PARAGRAPH_RE.finditer(
            text
        )
    ):
        target_article = _normalize_article_label(
            source_article
        )
        target_paragraph = _subparagraph_containing_paragraph(
            text,
            plural_match.start(),
        )

        if not target_paragraph:
            continue

        targets = (
            LegalAddress(
                article=target_article,
                paragraph=target_paragraph,
                subparagraph="1",
            ),
            LegalAddress(
                article=target_article,
                paragraph=target_paragraph,
                subparagraph="2",
            ),
        )

        yield _Candidate(
            occurrence=_subparagraph_internal_occurrence(
                text=text,
                start=plural_match.start(),
                end=plural_match.end(),
                source_celex=source_celex,
                source_article=source_article,
                targets=targets,
                reference_kind="SUBPARAGRAPH",
                detection_pattern="subparagraph_internal",
            ),
            priority=92,
        )

    for ordinal_match in _SUBPARAGRAPH_ORDINAL_RE.finditer(text):
        ordinal = _subparagraph_ordinal_number(
            ordinal_match.group("ordinal")
        )
        if ordinal is None:
            continue

        prefix_start = max(0, ordinal_match.start() - 180)
        prefix = text[prefix_start:ordinal_match.start()]
        suffix = text[
            ordinal_match.end():
            min(len(text), ordinal_match.end() + 280)
        ]

        target_article: Optional[str] = None
        target_paragraph: Optional[str] = None
        anchor_end = ordinal_match.end()

        backward_article = _SUBPARAGRAPH_BACKWARD_ARTICLE_RE.search(prefix)
        backward_paragraph = _SUBPARAGRAPH_BACKWARD_PARAGRAPH_RE.search(prefix)

        if backward_article is not None:
            target_article = _normalize_article_label(
                backward_article.group("article")
            )
            target_paragraph = _normalize_simple_token(
                backward_article.group("paragraph")
            )
        elif backward_paragraph is not None:
            target_article = _normalize_article_label(source_article)
            target_paragraph = _normalize_simple_token(
                backward_paragraph.group("paragraph")
            )
        else:
            forward_paragraph = _SUBPARAGRAPH_FORWARD_PARAGRAPH_RE.match(
                suffix
            )
            forward_article = _SUBPARAGRAPH_FORWARD_ARTICLE_RE.match(
                suffix
            )

            if forward_paragraph is not None:
                if forward_paragraph.group("that_article"):
                    continue
                target_article = (
                    _normalize_article_label(
                        forward_paragraph.group("article")
                    )
                    if forward_paragraph.group("article")
                    else _normalize_article_label(source_article)
                )
                target_paragraph = _normalize_simple_token(
                    forward_paragraph.group("paragraph")
                )
                anchor_end = ordinal_match.end() + forward_paragraph.end()

            elif _SUBPARAGRAPH_FORWARD_THIS_PARAGRAPH_RE.match(
                suffix
            ) is not None:
                target_article = _normalize_article_label(source_article)
                target_paragraph = _subparagraph_containing_paragraph(
                    text,
                    ordinal_match.start(),
                )
                this_paragraph_match = (
                    _SUBPARAGRAPH_FORWARD_THIS_PARAGRAPH_RE.match(
                        suffix
                    )
                )
                assert this_paragraph_match is not None
                anchor_end = (
                    ordinal_match.end()
                    + this_paragraph_match.end()
                )

            elif forward_article is not None:
                target_article = _normalize_article_label(
                    forward_article.group("article")
                )
                target_paragraph = _normalize_simple_token(
                    forward_article.group("paragraph")
                )
                anchor_end = ordinal_match.end() + forward_article.end()

            elif (
                _SUBPARAGRAPH_FORWARD_THIS_ARTICLE_RE.match(suffix)
                is not None
                or _SUBPARAGRAPH_FORWARD_THAT_ARTICLE_RE.match(suffix)
                is not None
            ):
                continue
            else:
                continue

        if target_article is None:
            target_article = ""

        if _subparagraph_direct_external_after(text, anchor_end):
            continue

        span_start = ordinal_match.start()
        span_end = ordinal_match.end()
        point_values = ""

        point_before = _SUBPARAGRAPH_POINT_BEFORE_RE.search(prefix)
        if point_before is not None:
            span_start = prefix_start + point_before.start()
            point_values = point_before.group("points")

        point_after = _SUBPARAGRAPH_POINT_AFTER_RE.match(suffix)
        if point_after is not None:
            point_after_end = ordinal_match.end() + point_after.end()
            if _subparagraph_direct_external_after(
                text,
                point_after_end,
            ):
                continue
            span_end = point_after_end
            point_values = point_after.group("points")

        base = LegalAddress(
            article=target_article,
            paragraph=target_paragraph,
            subparagraph=ordinal,
        )

        if point_values:
            components = _subparagraph_point_components(point_values)
            if not components:
                continue
            targets = tuple(
                LegalAddress(
                    article=base.article,
                    paragraph=base.paragraph,
                    subparagraph=base.subparagraph,
                    point=point,
                    subpoint=subpoint,
                )
                for point, subpoint in components
            )
            yield _Candidate(
                occurrence=_subparagraph_internal_occurrence(
                    text=text,
                    start=span_start,
                    end=span_end,
                    source_celex=source_celex,
                    source_article=source_article,
                    targets=targets,
                    reference_kind="POINT",
                    detection_pattern="point_subparagraph",
                ),
                priority=94,
            )
            continue

        yield _Candidate(
            occurrence=_subparagraph_internal_occurrence(
                text=text,
                start=span_start,
                end=span_end,
                source_celex=source_celex,
                source_article=source_article,
                targets=(base,),
                reference_kind="SUBPARAGRAPH",
                detection_pattern="subparagraph_internal",
            ),
            priority=92,
        )


def _point_of_article_candidates(
    text: str,
    *,
    source_celex: str,
    source_article: str,
) -> Iterable[_Candidate]:
    """Yield point references explicitly anchored to an Article."""
    for match in _POINT_OF_ARTICLE_RE.finditer(
        text
    ):
        anchor = _parse_article_token(
            match.group(
                "article"
            )
        )

        point = _normalize_point_token(
            match.group(
                "point"
            )
        )

        target = LegalAddress(
            article=anchor.article,
            paragraph=anchor.paragraph,
            point=point,
        )

        yield _Candidate(
            occurrence=_occurrence(
                text=text,
                match=match,
                source_celex=source_celex,
                source_article=source_article,
                status=RESOLVED,
                targets=(
                    target,
                ),
                reference_kind="POINT",
                detection_pattern="point_of_article",
            ),
            priority=90,
        )


def _article_candidates(
    text: str,
    *,
    source_celex: str,
    source_article: str,
) -> Iterable[_Candidate]:
    """Yield absolute Article/list/range references within the current act."""
    for match in _ARTICLE_LIST_OR_RANGE_RE.finditer(
        text
    ):
        targets = _expand_article_values(
            match.group(
                "values"
            )
        )

        yield _Candidate(
            occurrence=_occurrence(
                text=text,
                match=match,
                source_celex=source_celex,
                source_article=source_article,
                status=RESOLVED,
                targets=targets,
                reference_kind="ARTICLE",
                detection_pattern="article_absolute",
            ),
            priority=70,
        )


def _point_relative_candidates(
    text: str,
    *,
    source_celex: str,
    source_article: str,
) -> Iterable[_Candidate]:
    """Yield point list/range references relative to the source Article."""
    for match in _POINT_LIST_OR_RANGE_RE.finditer(
        text
    ):
        targets = _expand_point_values(
            match.group(
                "values"
            ),
            source_article,
        )

        yield _Candidate(
            occurrence=_occurrence(
                text=text,
                match=match,
                source_celex=source_celex,
                source_article=source_article,
                status=RESOLVED,
                targets=targets,
                reference_kind="POINT",
                detection_pattern="point_relative",
            ),
            priority=65,
        )


def _deictic_candidates(
    text: str,
    *,
    source_celex: str,
    source_article: str,
) -> Iterable[_Candidate]:
    """Yield safe and ambiguous Article-level deictic references."""
    for match in _THIS_ARTICLE_RE.finditer(
        text
    ):
        yield _Candidate(
            occurrence=_occurrence(
                text=text,
                match=match,
                source_celex=source_celex,
                source_article=source_article,
                status=RESOLVED,
                targets=(
                    LegalAddress(
                        article=source_article
                    ),
                ),
                reference_kind="DEICTIC_ARTICLE",
                detection_pattern="this_article",
            ),
            priority=50,
        )

    for match in _THAT_ARTICLE_RE.finditer(
        text
    ):
        yield _Candidate(
            occurrence=_occurrence(
                text=text,
                match=match,
                source_celex=source_celex,
                source_article=source_article,
                status=UNRESOLVED,
                targets=(),
                reference_kind="DEICTIC_ARTICLE",
                detection_pattern="that_article_unresolved",
            ),
            priority=50,
        )


# ---------------------------------------------------------------------------
# Overlap handling
# ---------------------------------------------------------------------------


def _overlaps(
    left: InternalReferenceOccurrence,
    right: InternalReferenceOccurrence,
) -> bool:
    """Return whether two occurrence spans overlap."""
    return not (
        left.char_end
        <= right.char_start
        or right.char_end
        <= left.char_start
    )


def _select_non_overlapping(
    candidates: Iterable[_Candidate],
) -> List[InternalReferenceOccurrence]:
    """Select compound/high-priority candidates and suppress inner matches.

    Selection order:
    1. higher semantic priority;
    2. longer span;
    3. earlier source position.

    Final public output is sorted back into source order.
    """
    ranked = sorted(
        candidates,
        key=lambda candidate: (
            -candidate.priority,
            -(
                candidate.occurrence.char_end
                - candidate.occurrence.char_start
            ),
            candidate.occurrence.char_start,
            candidate.occurrence.char_end,
        ),
    )

    selected: List[
        InternalReferenceOccurrence
    ] = []

    for candidate in ranked:
        occurrence = candidate.occurrence

        if any(
            _overlaps(
                occurrence,
                existing,
            )
            for existing in selected
        ):
            continue

        selected.append(
            occurrence
        )

    return sorted(
        selected,
        key=lambda occurrence: (
            occurrence.char_start,
            occurrence.char_end,
            occurrence.reference_kind,
        ),
    )




@dataclass(frozen=True, slots=True)
class _ValidatedLegalScope:
    # Validated Stage3 legal-scope span used during post-processing.
    char_start: int
    char_end: int
    target_celex: str
    resolution_status: str
    scope_kind: str


class LegalScopeValidationError(ValueError):
    pass


def _canonical_scope_celex(
    value: str,
) -> str:
    # Normalize the consolidated CELEX form used by the current POC.
    text = str(
        value or ""
    ).strip().upper()

    consolidated = re.fullmatch(
        r"0(?P<year>\d{4})(?P<type>[RLD])(?P<number>\d{4})(?:-\d{8})?",
        text,
    )

    if consolidated is not None:
        return (
            "3"
            + consolidated.group("year")
            + consolidated.group("type")
            + consolidated.group("number")
        )

    return text


def _validate_legal_scopes(
    legal_scopes: Optional[Sequence[dict]],
    *,
    text_length: int,
) -> Tuple[_ValidatedLegalScope, ...]:
    # None preserves legacy behavior exactly.
    if legal_scopes is None:
        return ()

    if isinstance(
        legal_scopes,
        (
            str,
            bytes,
            dict,
        ),
    ):
        raise LegalScopeValidationError(
            "legal_scopes must be a sequence of dict objects."
        )

    validated: List[_ValidatedLegalScope] = []

    for index, raw_scope in enumerate(
        legal_scopes
    ):
        if not isinstance(
            raw_scope,
            dict,
        ):
            raise LegalScopeValidationError(
                f"legal_scopes[{index}] must be a dict."
            )

        start = raw_scope.get(
            "char_start"
        )

        end = raw_scope.get(
            "char_end"
        )

        if (
            not isinstance(
                start,
                int,
            )
            or isinstance(
                start,
                bool,
            )
        ):
            raise LegalScopeValidationError(
                f"legal_scopes[{index}].char_start must be an int."
            )

        if (
            not isinstance(
                end,
                int,
            )
            or isinstance(
                end,
                bool,
            )
        ):
            raise LegalScopeValidationError(
                f"legal_scopes[{index}].char_end must be an int."
            )

        if not (
            0
            <= start
            < end
            <= text_length
        ):
            raise LegalScopeValidationError(
                "Invalid legal-scope span at index "
                f"{index}: {start}:{end} for text length {text_length}."
            )

        status = str(
            raw_scope.get(
                "resolution_status",
                "",
            )
            or ""
        ).strip().upper()

        if status not in {
            RESOLVED,
            UNRESOLVED,
        }:
            raise LegalScopeValidationError(
                "Unsupported legal-scope resolution status at index "
                f"{index}: {status!r}."
            )

        target_celex = _canonical_scope_celex(
            str(
                raw_scope.get(
                    "target_celex",
                    "",
                )
                or ""
            )
        )

        if (
            status == RESOLVED
            and not target_celex
        ):
            raise LegalScopeValidationError(
                "Resolved legal scope must provide target_celex "
                f"at index {index}."
            )

        validated.append(
            _ValidatedLegalScope(
                char_start=start,
                char_end=end,
                target_celex=target_celex,
                resolution_status=status,
                scope_kind=str(
                    raw_scope.get(
                        "scope_kind",
                        "",
                    )
                    or ""
                ).strip(),
            )
        )

    ordered = sorted(
        validated,
        key=lambda scope: (
            scope.char_start,
            scope.char_end,
        ),
    )

    for left_index, left in enumerate(
        ordered
    ):
        for right in ordered[
            left_index + 1:
        ]:
            if right.char_start >= left.char_end:
                break

            nested = (
                (
                    left.char_start
                    <= right.char_start
                    and right.char_end
                    <= left.char_end
                )
                or (
                    right.char_start
                    <= left.char_start
                    and left.char_end
                    <= right.char_end
                )
            )

            if not nested:
                raise LegalScopeValidationError(
                    "Partially overlapping legal scopes are not supported: "
                    f"{left.char_start}:{left.char_end} and "
                    f"{right.char_start}:{right.char_end}."
                )

    return tuple(
        ordered
    )


def _effective_scope_for_occurrence(
    occurrence: InternalReferenceOccurrence,
    scopes: Sequence[_ValidatedLegalScope],
) -> Optional[_ValidatedLegalScope]:
    # Use the innermost structured scope containing the occurrence.
    containing: List[_ValidatedLegalScope] = []

    for scope in scopes:
        overlaps = not (
            occurrence.char_end
            <= scope.char_start
            or scope.char_end
            <= occurrence.char_start
        )

        if not overlaps:
            continue

        contained = (
            scope.char_start
            <= occurrence.char_start
            and occurrence.char_end
            <= scope.char_end
        )

        if not contained:
            raise LegalScopeValidationError(
                "Reference occurrence partially overlaps a legal scope: "
                f"{occurrence.char_start}:{occurrence.char_end} versus "
                f"{scope.char_start}:{scope.char_end}."
            )

        containing.append(
            scope
        )

    if not containing:
        return None

    return min(
        containing,
        key=lambda scope: (
            scope.char_end
            - scope.char_start,
            -scope.char_start,
        ),
    )


def _apply_legal_scopes(
    occurrences: Sequence[InternalReferenceOccurrence],
    *,
    source_celex: str,
    scopes: Sequence[_ValidatedLegalScope],
    host_scope_override_spans: Sequence[
        Tuple[
            int,
            int,
        ]
    ] = (),
) -> List[InternalReferenceOccurrence]:
    # Prevent false host-act edges inside a resolved foreign legal scope.
    if not scopes:
        return list(
            occurrences
        )

    canonical_source = _canonical_scope_celex(
        source_celex
    )

    host_scope_override_span_set = set(
        host_scope_override_spans
    )

    result: List[InternalReferenceOccurrence] = []

    for occurrence in occurrences:
        scope = _effective_scope_for_occurrence(
            occurrence,
            scopes,
        )

        if scope is None:
            result.append(
                occurrence
            )
            continue

        effective_scope_celex = (
            scope.target_celex
            if scope.resolution_status
            == RESOLVED
            else ""
        )

        host_scope_override = (
            (
                occurrence.char_start,
                occurrence.char_end,
            )
            in host_scope_override_span_set
        )

        should_externalize = (
            occurrence.resolution_status
            == RESOLVED
            and scope.resolution_status
            == RESOLVED
            and bool(
                effective_scope_celex
            )
            and effective_scope_celex
            != canonical_source
            and not host_scope_override
        )

        result.append(
            InternalReferenceOccurrence(
                source_celex=occurrence.source_celex,
                source_article=occurrence.source_article,
                matched_text=occurrence.matched_text,
                char_start=occurrence.char_start,
                char_end=occurrence.char_end,
                resolution_status=(
                    EXTERNAL_ACT
                    if should_externalize
                    else occurrence.resolution_status
                ),
                targets=(
                    ()
                    if should_externalize
                    else occurrence.targets
                ),
                reference_kind=occurrence.reference_kind,
                detection_pattern=occurrence.detection_pattern,
                external_act_text=occurrence.external_act_text,
                effective_scope_celex=effective_scope_celex,
                external_target_celex=occurrence.external_target_celex,
            )
        )

    return result


class ExternalTargetBindingError(ValueError):
    """Raised when phrase-level external target binding is contradictory."""


@dataclass(frozen=True, slots=True)
class _ExternalPhraseBinding:
    char_start: int
    char_end: int
    target_celex: str
    binding_kind: str


def _phrase_act_type(
    matched_text: str,
) -> str:
    match = _EXTERNAL_ACT_TYPE_RE.search(
        str(
            matched_text or ""
        )
    )

    if match is None:
        return ""

    return match.group(
        1
    ).upper()


def _effective_source_celex_for_span(
    *,
    source_celex: str,
    scopes: Sequence[_ValidatedLegalScope],
    char_start: int,
    char_end: int,
) -> str:
    containing: List[_ValidatedLegalScope] = []

    for scope in scopes:
        overlaps = not (
            char_end <= scope.char_start
            or scope.char_end <= char_start
        )

        if not overlaps:
            continue

        contained = (
            scope.char_start <= char_start
            and char_end <= scope.char_end
        )

        if not contained:
            raise ExternalTargetBindingError(
                "External phrase partially overlaps a legal scope: "
                f"{char_start}:{char_end} versus "
                f"{scope.char_start}:{scope.char_end}."
            )

        containing.append(scope)

    if not containing:
        return _canonical_scope_celex(
            source_celex
        )

    innermost = min(
        containing,
        key=lambda scope: (
            scope.char_end - scope.char_start,
            -scope.char_start,
        ),
    )

    if (
        innermost.resolution_status != RESOLVED
        or not innermost.target_celex
    ):
        return ""

    return innermost.target_celex


def _resolve_pronominal_external_target(
    text: str,
    *,
    candidate_start: int,
    act_type: str,
    source_article: str,
    effective_source_celex: str,
) -> str:
    if not effective_source_celex:
        return ""

    paragraph_start = text.rfind(
        "\n",
        0,
        candidate_start,
    )

    if paragraph_start < 0:
        paragraph_start = 0
    else:
        paragraph_start += 1

    windows = (
        paragraph_start,
        max(
            0,
            candidate_start - 800,
        ),
    )

    wanted_type = act_type.upper()

    for window_start in windows:
        prefix = text[
            window_start:
            candidate_start
        ]

        references = (
            legal_references.extract_reference_occurrences(
                prefix,
                source_celex=effective_source_celex,
                source_article=source_article,
            )
        )

        matching = [
            occurrence
            for occurrence in references
            if (
                not occurrence.is_self_reference
                and _phrase_act_type(
                    occurrence.matched_text
                ) == wanted_type
            )
        ]

        if not matching:
            continue

        nearest = max(
            matching,
            key=lambda occurrence: (
                occurrence.char_end,
                occurrence.char_start,
            ),
        )

        return _canonical_scope_celex(
            nearest.target_celex
        )

    return ""


def _resolve_coordinated_external_target(
    text: str,
    *,
    candidate_start: int,
    candidate_end: int,
    source_article: str,
    effective_source_celex: str,
) -> str:
    if not effective_source_celex:
        return ""

    phrase = text[
        candidate_start:
        min(
            len(
                text
            ),
            candidate_end + 220,
        )
    ]

    references = (
        legal_references.extract_reference_occurrences(
            phrase,
            source_celex=effective_source_celex,
            source_article=source_article,
        )
    )

    external = [
        occurrence
        for occurrence in references
        if not occurrence.is_self_reference
    ]

    if not external:
        return ""

    first = min(
        external,
        key=lambda occurrence: (
            occurrence.char_start,
            occurrence.char_end,
        ),
    )

    return _canonical_scope_celex(
        first.target_celex
    )



def _strict_external_bridge_to_explicit_act_kind(
    bridge: str,
) -> str:
    """Return a safe strict-structure -> explicit-act bridge kind."""
    value = str(
        bridge or ""
    ).replace(
        "\xa0",
        " ",
    )

    if len(value) > 100:
        return ""

    if re.search(
        r"[.;:!?\r\n]",
        value,
    ):
        return ""

    normalized = re.sub(
        r"\s+",
        " ",
        value,
    ).strip()

    if not normalized:
        return ""

    if not re.search(
        r"""
        \b
        (?:of|to)
        (?:
            \s+
            Commission
            \s+
            Implementing
        )?
        $
        """,
        normalized,
        re.IGNORECASE | re.VERBOSE,
    ):
        return ""

    allowed_words = {
        "of",
        "to",
        "and",
        "or",
        "point",
        "points",
        "paragraph",
        "paragraphs",
        "annex",
        "part",
        "title",
        "chapter",
        "section",
        "sections",
        "subsection",
        "subsections",
        "template",
        "commission",
        "implementing",
    }

    for token in re.findall(
        r"[A-Za-z]+",
        normalized,
    ):
        lowered = token.casefold()

        if lowered in allowed_words:
            continue

        if len(token) == 1:
            continue

        if re.fullmatch(
            r"[IVXLCDM]+",
            token,
            re.IGNORECASE,
        ):
            continue

        return ""

    direct = normalized.casefold()

    if direct in {
        "of",
        "to",
    }:
        return "DIRECT"

    if re.search(
        r"\b(?:Annex|Part|Title|Chapter|Section|Sections|Subsection|Subsections)\b",
        normalized,
        re.IGNORECASE,
    ):
        return "STRUCTURE_CHAIN"

    if re.search(
        r"\b(?:point|points|paragraph|paragraphs|Template)\b",
        normalized,
        re.IGNORECASE,
    ):
        return "SELECTOR_BRIDGE"

    return "FREE_BRIDGE"


def _strict_external_pronominal_suffix(
    suffix: str,
) -> Optional[re.Match[str]]:
    """Match only proven structural pronoun shapes from the strict corpus."""
    return re.match(
        r"""
        \s*
        (?:
            of
            \s+
            the
            \s+
            Annex
            \s+
            to
            \s+
            that
            |
            to
            \s+
            that
        )
        \s+
        (?P<act_type>Regulation|Directive|Decision)
        \b
        """,
        str(
            suffix or ""
        ).replace(
            "\xa0",
            " ",
        ),
        re.IGNORECASE | re.VERBOSE,
    )


def _strict_external_amendment_bridge_is_safe(
    bridge: str,
) -> bool:
    """Recognise an explicit preceding act introducing an amendment clause."""
    value = str(
        bridge or ""
    ).replace(
        "\xa0",
        " ",
    )

    if len(value) > 220:
        return False

    normalized = re.sub(
        r"\s+",
        " ",
        value,
    ).strip()

    if not re.search(
        r"\bis\s+amended\s+as\s+follows\s*:",
        normalized,
        re.IGNORECASE,
    ):
        return False

    return bool(
        re.search(
            r"\b(?:added|inserted|replaced)\s+in\s*$",
            normalized,
            re.IGNORECASE,
        )
    )


def _strict_external_explicit_references(
    fragment: str,
    *,
    effective_source_celex: str,
    source_article: str,
):
    references = (
        legal_references.extract_reference_occurrences(
            fragment,
            source_celex=effective_source_celex,
            source_article=source_article,
        )
    )

    return [
        occurrence
        for occurrence in references
        if not occurrence.is_self_reference
    ]


def _collect_strict_structure_external_bindings(
    text: str,
    *,
    source_celex: str,
    source_article: str,
    scopes: Sequence[_ValidatedLegalScope],
) -> Tuple[_ExternalPhraseBinding, ...]:
    """Collect fail-closed external bindings for strict structure references."""
    canonical_host = _canonical_scope_celex(
        source_celex
    )

    bindings: List[_ExternalPhraseBinding] = []

    for strict_match in _STRICT_STRUCTURE_RE.finditer(
        text
    ):
        strict_start = strict_match.start()
        strict_end = strict_match.end()

        effective_source = (
            _effective_source_celex_for_span(
                source_celex=source_celex,
                scopes=scopes,
                char_start=strict_start,
                char_end=strict_end,
            )
        )

        if not effective_source:
            continue

        suffix_end = min(
            len(text),
            strict_end + 220,
        )
        suffix = text[
            strict_end:
            suffix_end
        ]

        external_after = (
            _strict_external_explicit_references(
                suffix,
                effective_source_celex=effective_source,
                source_article=source_article,
            )
        )

        explicit_binding_added = False

        for reference in sorted(
            external_after,
            key=lambda occurrence: (
                occurrence.char_start,
                occurrence.char_end,
            ),
        ):
            target_celex = _canonical_scope_celex(
                reference.target_celex
            )

            if (
                not target_celex
                or target_celex
                == canonical_host
            ):
                continue

            bridge = suffix[
                :reference.char_start
            ]

            bridge_kind = (
                _strict_external_bridge_to_explicit_act_kind(
                    bridge
                )
            )

            if not bridge_kind:
                continue

            bindings.append(
                _ExternalPhraseBinding(
                    char_start=strict_start,
                    char_end=strict_end,
                    target_celex=target_celex,
                    binding_kind=(
                        "STRICT_STRUCTURE_EXTERNAL_"
                        + bridge_kind
                    ),
                )
            )

            explicit_binding_added = True
            break

        if explicit_binding_added:
            continue

        pronoun_suffix = text[
            strict_end:
            min(
                len(text),
                strict_end + 120,
            )
        ]

        pronoun_match = (
            _strict_external_pronominal_suffix(
                pronoun_suffix
            )
        )

        if pronoun_match is not None:
            target_celex = (
                _resolve_pronominal_external_target(
                    text,
                    candidate_start=strict_start,
                    act_type=pronoun_match.group(
                        "act_type"
                    ),
                    source_article=source_article,
                    effective_source_celex=effective_source,
                )
            )

            target_celex = _canonical_scope_celex(
                target_celex
            )

            if (
                target_celex
                and target_celex
                != canonical_host
            ):
                bindings.append(
                    _ExternalPhraseBinding(
                        char_start=strict_start,
                        char_end=strict_end,
                        target_celex=target_celex,
                        binding_kind=(
                            "STRICT_STRUCTURE_EXTERNAL_PRONOMINAL"
                        ),
                    )
                )
                continue

        prefix_start = max(
            0,
            strict_start - 260,
        )
        prefix = text[
            prefix_start:
            strict_start
        ]

        external_before = (
            _strict_external_explicit_references(
                prefix,
                effective_source_celex=effective_source,
                source_article=source_article,
            )
        )

        for reference in sorted(
            external_before,
            key=lambda occurrence: (
                occurrence.char_end,
                occurrence.char_start,
            ),
            reverse=True,
        ):
            target_celex = _canonical_scope_celex(
                reference.target_celex
            )

            if (
                not target_celex
                or target_celex
                == canonical_host
            ):
                continue

            reference_end = (
                prefix_start
                + reference.char_end
            )

            bridge = text[
                reference_end:
                strict_start
            ]

            if not _strict_external_amendment_bridge_is_safe(
                bridge
            ):
                continue

            bindings.append(
                _ExternalPhraseBinding(
                    char_start=strict_start,
                    char_end=strict_end,
                    target_celex=target_celex,
                    binding_kind=(
                        "STRICT_STRUCTURE_EXTERNAL_AMENDMENT_ANTECEDENT"
                    ),
                )
            )
            break

    return tuple(
        bindings
    )


def _collect_external_phrase_bindings(
    text: str,
    *,
    source_celex: str,
    source_article: str,
    scopes: Sequence[_ValidatedLegalScope],
) -> Tuple[_ExternalPhraseBinding, ...]:
    bindings: List[_ExternalPhraseBinding] = []

    for regex in (
        _PRONOMINAL_EXTERNAL_ARTICLE_RE,
        _PRONOMINAL_EXTERNAL_NESTED_RE,
    ):
        for match in regex.finditer(
            text
        ):
            effective_source = (
                _effective_source_celex_for_span(
                    source_celex=source_celex,
                    scopes=scopes,
                    char_start=match.start(),
                    char_end=match.end(),
                )
            )

            target_celex = (
                _resolve_pronominal_external_target(
                    text,
                    candidate_start=match.start(),
                    act_type=match.group(
                        "act_type"
                    ),
                    source_article=source_article,
                    effective_source_celex=effective_source,
                )
            )

            bindings.append(
                _ExternalPhraseBinding(
                    char_start=match.start(),
                    char_end=match.end(),
                    target_celex=target_celex,
                    binding_kind="PRONOMINAL_EXTERNAL",
                )
            )

    for match in _COORDINATED_EXTERNAL_RE.finditer(
        text
    ):
        effective_source = (
            _effective_source_celex_for_span(
                source_celex=source_celex,
                scopes=scopes,
                char_start=match.start(),
                char_end=match.end(),
            )
        )

        target_celex = (
            _resolve_coordinated_external_target(
                text,
                candidate_start=match.start(),
                candidate_end=match.end(),
                source_article=source_article,
                effective_source_celex=effective_source,
            )
        )

        bindings.append(
            _ExternalPhraseBinding(
                char_start=match.start(),
                char_end=match.end(),
                target_celex=target_celex,
                binding_kind="COORDINATED_EXTERNAL",
            )
        )

    bindings.extend(
        _collect_strict_structure_external_bindings(
            text,
            source_celex=source_celex,
            source_article=source_article,
            scopes=scopes,
        )
    )

    return tuple(bindings)


def _occurrence_overlaps_span(
    occurrence: InternalReferenceOccurrence,
    *,
    char_start: int,
    char_end: int,
) -> bool:
    return not (
        occurrence.char_end <= char_start
        or char_end <= occurrence.char_start
    )


def _with_external_target(
    occurrence: InternalReferenceOccurrence,
    *,
    target_celex: str,
    force_externalize: bool = False,
) -> InternalReferenceOccurrence:
    canonical_target = _canonical_scope_celex(
        target_celex
    )

    if not canonical_target:
        return occurrence

    if (
        occurrence.external_target_celex
        and occurrence.external_target_celex != canonical_target
    ):
        raise ExternalTargetBindingError(
            "Conflicting external targets for occurrence "
            f"{occurrence.char_start}:{occurrence.char_end}: "
            f"{occurrence.external_target_celex!r} versus "
            f"{canonical_target!r}."
        )

    should_externalize = (
        force_externalize
        or occurrence.resolution_status == RESOLVED
    )

    return InternalReferenceOccurrence(
        source_celex=occurrence.source_celex,
        source_article=occurrence.source_article,
        matched_text=occurrence.matched_text,
        char_start=occurrence.char_start,
        char_end=occurrence.char_end,
        resolution_status=(
            EXTERNAL_ACT
            if should_externalize
            else occurrence.resolution_status
        ),
        targets=(
            ()
            if should_externalize
            else occurrence.targets
        ),
        reference_kind=occurrence.reference_kind,
        detection_pattern=occurrence.detection_pattern,
        external_act_text=occurrence.external_act_text,
        effective_scope_celex=occurrence.effective_scope_celex,
        external_target_celex=canonical_target,
    )


def _apply_external_phrase_bindings(
    text: str,
    occurrences: Sequence[InternalReferenceOccurrence],
    *,
    source_celex: str,
    source_article: str,
    scopes: Sequence[_ValidatedLegalScope],
) -> List[InternalReferenceOccurrence]:
    bindings = _collect_external_phrase_bindings(
        text,
        source_celex=source_celex,
        source_article=source_article,
        scopes=scopes,
    )

    if not bindings:
        return list(
            occurrences
        )

    result: List[InternalReferenceOccurrence] = []

    for occurrence in occurrences:
        overlapping_bindings = [
            binding
            for binding in bindings
            if (
                not binding.binding_kind.startswith(
                    "STRICT_STRUCTURE_EXTERNAL_"
                )
                or occurrence.detection_pattern
                == "strict_structure"
            )
            and _occurrence_overlaps_span(
                occurrence,
                char_start=binding.char_start,
                char_end=binding.char_end,
            )
        ]

        if not overlapping_bindings:
            result.append(
                occurrence
            )
            continue

        proven_targets = {
            binding.target_celex
            for binding in overlapping_bindings
            if binding.target_celex
        }

        if len(proven_targets) > 1:
            raise ExternalTargetBindingError(
                "Conflicting phrase-level external targets for occurrence "
                f"{occurrence.char_start}:{occurrence.char_end}: "
                f"{sorted(proven_targets)!r}."
            )

        if proven_targets:
            strict_external_binding = any(
                binding.binding_kind.startswith(
                    "STRICT_STRUCTURE_EXTERNAL_"
                )
                for binding in overlapping_bindings
            )

            result.append(
                _with_external_target(
                    occurrence,
                    target_celex=next(
                        iter(
                            proven_targets
                        )
                    ),
                    force_externalize=strict_external_binding,
                )
            )
            continue

        # The phrase itself proves that the subdivision is not safely bound to
        # the host act, but no target CELEX could be established. Fail closed.
        if occurrence.resolution_status == RESOLVED:
            result.append(
                InternalReferenceOccurrence(
                    source_celex=occurrence.source_celex,
                    source_article=occurrence.source_article,
                    matched_text=occurrence.matched_text,
                    char_start=occurrence.char_start,
                    char_end=occurrence.char_end,
                    resolution_status=UNRESOLVED,
                    targets=(),
                    reference_kind=occurrence.reference_kind,
                    detection_pattern=occurrence.detection_pattern,
                    external_act_text=occurrence.external_act_text,
                    effective_scope_celex=occurrence.effective_scope_celex,
                    external_target_celex="",
                )
            )
            continue

        result.append(
            occurrence
        )

    return result

# ---------------------------------------------------------------------------
# Public extraction API
# ---------------------------------------------------------------------------


def extract_internal_reference_occurrences(
    text: str,
    *,
    source_celex: str = "",
    source_article: str = "",
    legal_scopes: Optional[Sequence[dict]] = None,
    structure_context: Optional[dict] = None,
) -> List[InternalReferenceOccurrence]:
    """Extract and resolve internal legal-address references from one text.

    Parameters
    ----------
    text:
        Stage3 Article text.
    source_celex:
        CELEX identifier of the source legal act.
    source_article:
        Canonical source Article identifier.  Callers should pass
        ``metadata.Article_number`` rather than infer it from the rendered
        Markdown heading.
    structure_context:
        Optional generic hierarchy context reserved for strict-structure
        extraction.  P1-03J5C1 introduces the backward-compatible API only;
        extraction semantics are added in the next transition.

    Returns
    -------
    list[InternalReferenceOccurrence]
        Deterministic occurrence list in source order.

    Notes
    -----
    - Stage3 Markdown Article headings are ignored as source identity markers.
    - References explicitly bound to another Regulation/Directive/Decision are
      returned with ``EXTERNAL_ACT`` and no current-act target.
    - ``that Article`` remains ``UNRESOLVED`` until a future antecedent resolver
      can prove its target.
    """
    source_text = str(
        text or ""
    )

    validated_scopes = _validate_legal_scopes(
        legal_scopes,
        text_length=len(
            source_text
        ),
    )

    canonical_source_article = (
        _normalize_article_label(
            source_article
        )
        or ""
    )

    if not canonical_source_article:
        # Relative references cannot be resolved safely without source identity.
        # Absolute Article references may still be extracted below.
        canonical_source_article = ""

    heading_span: Optional[
        Tuple[int, int]
    ] = None

    heading_match = _MARKDOWN_HEADING_RE.match(
        source_text
    )

    if heading_match is not None:
        heading_span = (
            heading_match.start(),
            heading_match.end(),
        )

    candidates: List[
        _Candidate
    ] = []

    host_scope_override_spans: Sequence[
        Tuple[
            int,
            int,
        ]
    ] = ()

    if structure_context is not None:
        host_scope_override_spans = (
            _strict_host_scope_override_spans(
                source_text,
                source_celex=source_celex,
                source_article=canonical_source_article,
                structure_context=structure_context,
                scopes=validated_scopes,
            )
        )

    candidate_iterators = (
        _external_candidates(
            source_text,
            source_celex=source_celex,
            source_article=canonical_source_article,
        ),
        _paragraph_candidates(
            source_text,
            source_celex=source_celex,
            source_article=canonical_source_article,
        ),
        _paragraph_implicit_candidates(
            source_text,
            source_celex=source_celex,
            source_article=canonical_source_article,
        ),
        _subparagraph_candidates(
            source_text,
            source_celex=source_celex,
            source_article=canonical_source_article,
        ),
        _point_of_article_candidates(
            source_text,
            source_celex=source_celex,
            source_article=canonical_source_article,
        ),
        _article_candidates(
            source_text,
            source_celex=source_celex,
            source_article=canonical_source_article,
        ),
        _point_relative_candidates(
            source_text,
            source_celex=source_celex,
            source_article=canonical_source_article,
        ),
        _deictic_candidates(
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
                    structure_context=structure_context,
                    scopes=validated_scopes,
                    host_scope_override_spans=(
                        host_scope_override_spans
                    ),
                ),
            )
        )

    for iterator in candidate_iterators:
        for candidate in iterator:
            occurrence = candidate.occurrence

            if heading_span is not None:
                heading_start, heading_end = heading_span

                if (
                    occurrence.char_start
                    < heading_end
                    and occurrence.char_end
                    > heading_start
                ):
                    continue

            # Relative references require a source Article.  Preserve them as
            # unresolved rather than inventing one.
            if (
                not canonical_source_article
                and occurrence.reference_kind
                in {
                    "PARAGRAPH",
                    "SUBPARAGRAPH",
                    "POINT",
                    "DEICTIC_ARTICLE",
                }
                and occurrence.resolution_status
                == RESOLVED
                and all(
                    target.article is None
                    or target.article == ""
                    for target in occurrence.targets
                )
            ):
                unresolved = InternalReferenceOccurrence(
                    source_celex=occurrence.source_celex,
                    source_article=occurrence.source_article,
                    matched_text=occurrence.matched_text,
                    char_start=occurrence.char_start,
                    char_end=occurrence.char_end,
                    resolution_status=UNRESOLVED,
                    targets=(),
                    reference_kind=occurrence.reference_kind,
                    detection_pattern=occurrence.detection_pattern,
                    external_act_text=occurrence.external_act_text,
                )

                candidates.append(
                    _Candidate(
                        occurrence=unresolved,
                        priority=candidate.priority,
                    )
                )

                continue

            candidates.append(
                candidate
            )

    occurrences = _select_non_overlapping(
        candidates
    )

    scoped_occurrences = _apply_legal_scopes(
        occurrences,
        source_celex=source_celex,
        scopes=validated_scopes,
        host_scope_override_spans=(
            host_scope_override_spans
        ),
    )

    return _apply_external_phrase_bindings(
        source_text,
        scoped_occurrences,
        source_celex=source_celex,
        source_article=canonical_source_article,
        scopes=validated_scopes,
    )
