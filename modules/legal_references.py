"""Canonical extraction of EU legal references from EKB article text.

This module is intentionally independent from Stage4 orchestration.

Responsibilities:
- recognize explicit CELEX identifiers;
- recognize common natural citations for Regulations, Directives and Decisions;
- recognize audited legacy Directive citations using two-digit years;
- normalize every recognized act to one canonical CELEX identity;
- preserve occurrence-level provenance, including TITLE versus BODY;
- distinguish self-references from external references;
- deduplicate acquisition targets without losing individual occurrences.

The module performs no network access. Acquisition policy remains the
responsibility of the Stage4 orchestration layer.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable, List, Optional, Set, Tuple


ReferenceTuple = Tuple[str, int, int]
TextSpan = Tuple[int, int]


_TYPE_TO_CODE = {
    "Regulation": "R",
    "Directive": "L",
    "Decision": "D",
}

_CODE_TO_TYPE = {
    value: key
    for key, value in _TYPE_TO_CODE.items()
}

_VALID_SOURCE_SECTIONS = {
    "TITLE",
    "BODY",
}


# ---------------------------------------------------------------------------
# Canonical CELEX handling
# ---------------------------------------------------------------------------

# Supports both base CELEX identifiers (3...) and consolidated identifiers
# (0...-YYYYMMDD) when normalizing source-document metadata.
_CANONICAL_CELEX_RE = re.compile(
    r"""
    ^\s*
    (?:CELEX\s*:\s*)?
    (?P<prefix>[03])
    (?P<year>\d{4})
    (?P<code>[RLD])
    (?P<number>\d+)
    (?:-(?P<version_date>\d{8}))?
    \s*$
    """,
    re.IGNORECASE | re.VERBOSE,
)

# Explicit references found inside article text remain deliberately
# conservative: they must be base-act CELEX identifiers beginning with "3".
_EXPLICIT_CELEX_RE = re.compile(
    r"""
    (?<![A-Z0-9])
    (?P<full>
        (?:CELEX\s*:\s*)?
        (?P<celex>
            3
            (?P<year>\d{4})
            (?P<code>[RLD])
            (?P<number>\d+)
        )
    )
    (?![A-Z0-9])
    """,
    re.IGNORECASE | re.VERBOSE,
)


# ---------------------------------------------------------------------------
# Natural legal citations
# ---------------------------------------------------------------------------

_DOCUMENT_TYPE = r"(?P<doc_type>Regulation|Directive|Decision)"

# Jurisdiction markers observed in EU legal citation practice.
_JURISDICTION = (
    r"(?:"
    r"EU"
    r"|EC"
    r"|EEC"
    r"|ECSC"
    r"|EURATOM"
    r"|EU\s*,\s*EURATOM"
    r")"
)

# "No" appears in several typographic forms in EU source material.
_NUMBER_MARKER = r"(?:No\.?|N[oº°]\.?|№)"

# Examples:
#   Regulation (EU) No 1093/2010
#   Regulation (EC) No 1606/2002
_NATURAL_NUMBER_YEAR_RE = re.compile(
    rf"""
    \b
    {_DOCUMENT_TYPE}
    \s*
    (?:\(\s*(?P<jurisdiction>{_JURISDICTION})\s*\)\s*)?
    (?P<number_marker>{_NUMBER_MARKER})
    \s*
    (?P<number>\d{{1,6}})
    \s*/\s*
    (?P<year>(?:19|20)\d{{2}})
    (?:\s*/\s*(?P<trailing_jurisdiction>{_JURISDICTION}))?
    """,
    re.IGNORECASE | re.VERBOSE,
)

# Examples:
#   Regulation (EU) 2019/2033
#   Directive (EU) 2019/2034
#   Directive 2013/36/EU
#   Decision (EU) 2021/1753
_NATURAL_YEAR_NUMBER_RE = re.compile(
    rf"""
    \b
    {_DOCUMENT_TYPE}
    \s*
    (?:\(\s*(?P<jurisdiction>{_JURISDICTION})\s*\)\s*)?
    (?P<year>(?:19|20)\d{{2}})
    \s*/\s*
    (?P<number>\d{{1,6}})
    (?:\s*/\s*(?P<trailing_jurisdiction>{_JURISDICTION}))?
    """,
    re.IGNORECASE | re.VERBOSE,
)

# Legacy forms confirmed by the CRR audit:
#   Directive 83/349/EEC
#   Directive 86/635/EEC
#   Directive 94/19/EC
#   Directive 98/26/EC
#
# The resolver is intentionally narrow:
# - Directive only;
# - exactly two year digits;
# - trailing EC or EEC marker required;
# - year expands to 19YY.
#
# This avoids guessing modern two-digit references without a proven legal
# citation convention.
_LEGACY_DIRECTIVE_TWO_DIGIT_YEAR_RE = re.compile(
    r"""
    \b
    (?P<doc_type>Directive)
    \s+
    (?P<year2>\d{2})
    \s*/\s*
    (?P<number>\d{1,6})
    \s*/\s*
    (?P<trailing_jurisdiction>EEC|EC)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

# Current Stage3 article serialization starts with a Markdown heading such as:
#   ### Article 520 : Amendment of Regulation (EU) No 648/2012
#
# This is used only as an automatic provenance hint. Callers may explicitly
# provide title_span when they have a stronger structural boundary.
_MARKDOWN_HEADING_RE = re.compile(
    r"^\s*#{1,6}[ \t]+[^\r\n]*(?:\r?\n|$)"
)


_MIN_SUPPORTED_YEAR = 1900
_MAX_SUPPORTED_YEAR = 2100


def _canonical_document_type(value: str) -> str:
    """Return the canonical EKB document-type label."""
    normalized = str(value).strip().casefold()

    aliases = {
        "regulation": "Regulation",
        "r": "Regulation",
        "directive": "Directive",
        "l": "Directive",
        "decision": "Decision",
        "d": "Decision",
    }

    canonical = aliases.get(normalized)

    if canonical is None:
        raise ValueError(
            f"Unsupported legal document type: {value!r}"
        )

    return canonical


def _normalize_title_span(
    text: str,
    title_span: Optional[TextSpan],
) -> Optional[TextSpan]:
    """Return a validated title span or infer the current Stage3 heading span."""
    if title_span is None:
        match = _MARKDOWN_HEADING_RE.match(text)

        if match is None:
            return None

        return (
            match.start(),
            match.end(),
        )

    if (
        not isinstance(title_span, tuple)
        or len(title_span) != 2
    ):
        raise ValueError(
            "title_span must be a (start, end) tuple"
        )

    start = int(
        title_span[0]
    )

    end = int(
        title_span[1]
    )

    if start < 0 or end <= start or end > len(text):
        raise ValueError(
            f"Invalid title_span {title_span!r} for text length {len(text)}"
        )

    return (
        start,
        end,
    )


def _source_section_for_match(
    match: re.Match[str],
    title_span: Optional[TextSpan],
) -> str:
    """Classify one occurrence as TITLE or BODY provenance."""
    if title_span is None:
        return "BODY"

    title_start, title_end = title_span

    if (
        match.start() >= title_start
        and match.end() <= title_end
    ):
        return "TITLE"

    return "BODY"


@dataclass(frozen=True, slots=True)
class LegalReferenceIdentity:
    """Canonical identity of one supported EU legal act."""

    document_type: str
    year: int
    number: int

    def __post_init__(self) -> None:
        canonical_type = _canonical_document_type(
            self.document_type
        )

        object.__setattr__(
            self,
            "document_type",
            canonical_type,
        )

        year = int(
            self.year
        )

        number = int(
            self.number
        )

        if not (
            _MIN_SUPPORTED_YEAR
            <= year
            <= _MAX_SUPPORTED_YEAR
        ):
            raise ValueError(
                f"Unsupported legal-act year: {year}"
            )

        if number <= 0:
            raise ValueError(
                f"Legal-act number must be positive: {number}"
            )

        object.__setattr__(
            self,
            "year",
            year,
        )

        object.__setattr__(
            self,
            "number",
            number,
        )

    @property
    def celex(self) -> str:
        """Return the canonical base-act CELEX identifier."""
        code = _TYPE_TO_CODE[
            self.document_type
        ]

        return (
            f"3"
            f"{self.year:04d}"
            f"{code}"
            f"{self.number:04d}"
        )

    def as_tuple(self) -> ReferenceTuple:
        """Return the tuple format expected by the current ELI scraper."""
        return (
            self.document_type,
            self.year,
            self.number,
        )

    @classmethod
    def from_celex(
        cls,
        value: str,
    ) -> Optional["LegalReferenceIdentity"]:
        """Parse a base or consolidated CELEX identity.

        Consolidated CELEX identifiers beginning with "0" are normalized back
        to the corresponding base-act identity beginning with "3".
        """
        match = _CANONICAL_CELEX_RE.fullmatch(
            str(value or "")
        )

        if not match:
            return None

        code = match.group(
            "code"
        ).upper()

        document_type = _CODE_TO_TYPE.get(
            code
        )

        if document_type is None:
            return None

        try:
            return cls(
                document_type=document_type,
                year=int(
                    match.group(
                        "year"
                    )
                ),
                number=int(
                    match.group(
                        "number"
                    )
                ),
            )
        except ValueError:
            return None


@dataclass(frozen=True, slots=True)
class LegalReferenceOccurrence:
    """One recognized legal-act reference occurrence with source provenance."""

    source_celex: str
    source_article: str
    target: LegalReferenceIdentity
    matched_text: str
    char_start: int
    char_end: int
    detection_pattern: str
    source_section: str = "BODY"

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

        section = str(
            self.source_section or "BODY"
        ).strip().upper()

        if section not in _VALID_SOURCE_SECTIONS:
            raise ValueError(
                f"Unsupported source section: {self.source_section!r}"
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
            str(
                self.source_article or ""
            ).strip(),
        )

        object.__setattr__(
            self,
            "source_section",
            section,
        )

    @property
    def target_celex(self) -> str:
        """Return the canonical CELEX of the referenced act."""
        return self.target.celex

    @property
    def is_self_reference(self) -> bool:
        """Return whether the occurrence points to its own source act."""
        source_identity = LegalReferenceIdentity.from_celex(
            self.source_celex
        )

        if source_identity is None:
            return False

        return (
            source_identity
            == self.target
        )

    def as_dict(self) -> dict:
        """Return a JSON-serializable provenance representation."""
        return {
            "source_celex":
                self.source_celex,

            "source_article":
                self.source_article,

            "source_section":
                self.source_section,

            "target_celex":
                self.target_celex,

            "document_type":
                self.target.document_type,

            "year":
                self.target.year,

            "number":
                self.target.number,

            "matched_text":
                self.matched_text,

            "char_start":
                self.char_start,

            "char_end":
                self.char_end,

            "detection_pattern":
                self.detection_pattern,

            "is_self_reference":
                self.is_self_reference,
        }


def canonicalize_celex(
    value: str,
) -> Optional[str]:
    """Return one canonical base-act CELEX identifier, if supported."""
    identity = LegalReferenceIdentity.from_celex(
        value
    )

    return (
        identity.celex
        if identity is not None
        else None
    )


def _build_occurrence(
    *,
    match: re.Match[str],
    source_celex: str,
    source_article: str,
    document_type: str,
    year: int,
    number: int,
    detection_pattern: str,
    title_span: Optional[TextSpan],
) -> Optional[LegalReferenceOccurrence]:
    """Build one validated reference occurrence from a regex match."""
    try:
        target = LegalReferenceIdentity(
            document_type=document_type,
            year=year,
            number=number,
        )
    except ValueError:
        return None

    return LegalReferenceOccurrence(
        source_celex=source_celex,
        source_article=source_article,
        target=target,
        matched_text=match.group(
            "full"
        )
        if "full" in match.groupdict()
        else match.group(0),
        char_start=match.start(),
        char_end=match.end(),
        detection_pattern=detection_pattern,
        source_section=_source_section_for_match(
            match,
            title_span,
        ),
    )


def _iter_explicit_celex_occurrences(
    text: str,
    *,
    source_celex: str,
    source_article: str,
    title_span: Optional[TextSpan],
) -> Iterable[LegalReferenceOccurrence]:
    """Yield explicit CELEX references found in text."""
    for match in _EXPLICIT_CELEX_RE.finditer(
        text
    ):
        code = match.group(
            "code"
        ).upper()

        document_type = _CODE_TO_TYPE.get(
            code
        )

        if document_type is None:
            continue

        occurrence = _build_occurrence(
            match=match,
            source_celex=source_celex,
            source_article=source_article,
            document_type=document_type,
            year=int(
                match.group(
                    "year"
                )
            ),
            number=int(
                match.group(
                    "number"
                )
            ),
            detection_pattern="explicit_celex",
            title_span=title_span,
        )

        if occurrence is not None:
            yield occurrence


def _iter_natural_number_year_occurrences(
    text: str,
    *,
    source_celex: str,
    source_article: str,
    title_span: Optional[TextSpan],
) -> Iterable[LegalReferenceOccurrence]:
    """Yield natural citations written as document-number / year."""
    for match in _NATURAL_NUMBER_YEAR_RE.finditer(
        text
    ):
        occurrence = _build_occurrence(
            match=match,
            source_celex=source_celex,
            source_article=source_article,
            document_type=match.group(
                "doc_type"
            ),
            year=int(
                match.group(
                    "year"
                )
            ),
            number=int(
                match.group(
                    "number"
                )
            ),
            detection_pattern="natural_number_year",
            title_span=title_span,
        )

        if occurrence is not None:
            yield occurrence


def _iter_natural_year_number_occurrences(
    text: str,
    *,
    source_celex: str,
    source_article: str,
    title_span: Optional[TextSpan],
) -> Iterable[LegalReferenceOccurrence]:
    """Yield natural citations written as four-digit-year / document-number."""
    for match in _NATURAL_YEAR_NUMBER_RE.finditer(
        text
    ):
        occurrence = _build_occurrence(
            match=match,
            source_celex=source_celex,
            source_article=source_article,
            document_type=match.group(
                "doc_type"
            ),
            year=int(
                match.group(
                    "year"
                )
            ),
            number=int(
                match.group(
                    "number"
                )
            ),
            detection_pattern="natural_year_number",
            title_span=title_span,
        )

        if occurrence is not None:
            yield occurrence


def _iter_legacy_directive_occurrences(
    text: str,
    *,
    source_celex: str,
    source_article: str,
    title_span: Optional[TextSpan],
) -> Iterable[LegalReferenceOccurrence]:
    """Yield audited legacy Directive citations written as YY/number/EC(EEC).

    The two-digit year is expanded to 19YY. The narrow EC/EEC-only pattern is
    deliberate and prevents unproven interpretation of modern two-digit-year
    references.
    """
    for match in _LEGACY_DIRECTIVE_TWO_DIGIT_YEAR_RE.finditer(
        text
    ):
        year = (
            1900
            + int(
                match.group(
                    "year2"
                )
            )
        )

        occurrence = _build_occurrence(
            match=match,
            source_celex=source_celex,
            source_article=source_article,
            document_type="Directive",
            year=year,
            number=int(
                match.group(
                    "number"
                )
            ),
            detection_pattern="legacy_directive_two_digit_year",
            title_span=title_span,
        )

        if occurrence is not None:
            yield occurrence


def extract_reference_occurrences(
    text: str,
    *,
    source_celex: str = "",
    source_article: str = "",
    title_span: Optional[TextSpan] = None,
) -> List[LegalReferenceOccurrence]:
    """Extract supported legal-act references from one Stage3 text.

    The returned list preserves every occurrence and its character span.
    Targets are not deduplicated here.

    TITLE/BODY provenance:
    - callers may provide an explicit ``title_span``;
    - otherwise the current Stage3 Markdown heading is detected automatically;
    - text without a detected/provided title span is classified as BODY.

    Self-references remain in the occurrence list so provenance stays complete.
    They are filtered only when building external acquisition targets.
    """
    source_text = str(
        text or ""
    )

    effective_title_span = _normalize_title_span(
        source_text,
        title_span,
    )

    occurrences = [
        *_iter_explicit_celex_occurrences(
            source_text,
            source_celex=source_celex,
            source_article=source_article,
            title_span=effective_title_span,
        ),
        *_iter_natural_number_year_occurrences(
            source_text,
            source_celex=source_celex,
            source_article=source_article,
            title_span=effective_title_span,
        ),
        *_iter_natural_year_number_occurrences(
            source_text,
            source_celex=source_celex,
            source_article=source_article,
            title_span=effective_title_span,
        ),
        *_iter_legacy_directive_occurrences(
            source_text,
            source_celex=source_celex,
            source_article=source_article,
            title_span=effective_title_span,
        ),
    ]

    # Guard against duplicate detections if current or future patterns overlap.
    # The key intentionally keeps occurrence-level source position and target.
    unique = {
        (
            occurrence.char_start,
            occurrence.char_end,
            occurrence.target_celex,
        ):
            occurrence

        for occurrence
        in occurrences
    }

    return sorted(
        unique.values(),
        key=lambda occurrence: (
            occurrence.char_start,
            occurrence.char_end,
            occurrence.target_celex,
        ),
    )


def external_target_identities(
    occurrences: Iterable[LegalReferenceOccurrence],
) -> Set[LegalReferenceIdentity]:
    """Deduplicate external targets while preserving occurrences separately."""
    return {
        occurrence.target
        for occurrence in occurrences
        if not occurrence.is_self_reference
    }


def external_target_tuples(
    occurrences: Iterable[LegalReferenceOccurrence],
) -> Set[ReferenceTuple]:
    """Return deduplicated external targets in the current EKB tuple format."""
    return {
        identity.as_tuple()
        for identity in external_target_identities(
            occurrences
        )
    }
