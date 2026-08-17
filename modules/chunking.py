"""Étape 4 : chunking JSON et découverte récursive des références CELEX."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from langchain_text_splitters import RecursiveCharacterTextSplitter

import config
from modules import eli_scraper, legal_addresses, legal_references, xml_parser


# Kept for backward compatibility with existing tests and callers that inspect
# the Stage4 explicit-CELEX grammar. Natural legal citations are now handled by
# modules.legal_references.
_CELEX_REGEX = re.compile(
    r"(?:CELEX:)?(3\d{4}(?:R|L|D)\d+)",
    re.IGNORECASE,
)

_CODE_TO_TYPE = {
    "R": "Regulation",
    "L": "Directive",
    "D": "Decision",
}


def _legal_address_value(
    value,
    name: str,
    default=None,
):
    """Read a legal-address field from either an object or a mapping."""
    if isinstance(
        value,
        dict,
    ):
        return value.get(
            name,
            default,
        )

    return getattr(
        value,
        name,
        default,
    )


def _serialize_legal_address_target(
    target,
) -> Dict:
    """Serialize one LegalAddress without coupling chunking to its module."""
    field_names = (
        "article",
        "paragraph",
        "subparagraph",
        "point",
        "subpoint",
        "part",
        "title",
        "chapter",
        "section",
        "subsection",
        "annex",
    )

    return {
        name:
            _legal_address_value(
                target,
                name,
                None,
            )
        for name
        in field_names
    }


def _serialize_legal_address_occurrence(
    occurrence,
    *,
    chunk_start: int,
) -> Dict:
    """Serialize one authoritative occurrence with source and chunk spans."""
    source_start = int(
        _legal_address_value(
            occurrence,
            "char_start",
            -1,
        )
    )

    source_end = int(
        _legal_address_value(
            occurrence,
            "char_end",
            -1,
        )
    )

    targets = (
        _legal_address_value(
            occurrence,
            "targets",
            (),
        )
        or ()
    )

    return {
        "source_celex":
            str(
                _legal_address_value(
                    occurrence,
                    "source_celex",
                    "",
                )
                or ""
            ),
        "source_article":
            str(
                _legal_address_value(
                    occurrence,
                    "source_article",
                    "",
                )
                or ""
            ),
        "matched_text":
            str(
                _legal_address_value(
                    occurrence,
                    "matched_text",
                    "",
                )
                or ""
            ),
        "source_char_start":
            source_start,
        "source_char_end":
            source_end,
        "chunk_char_start":
            source_start
            - chunk_start,
        "chunk_char_end":
            source_end
            - chunk_start,
        "resolution_status":
            str(
                _legal_address_value(
                    occurrence,
                    "resolution_status",
                    "",
                )
                or ""
            ),
        "targets":
            [
                _serialize_legal_address_target(
                    target
                )
                for target
                in targets
            ],
        "reference_kind":
            str(
                _legal_address_value(
                    occurrence,
                    "reference_kind",
                    "",
                )
                or ""
            ),
        "detection_pattern":
            str(
                _legal_address_value(
                    occurrence,
                    "detection_pattern",
                    "",
                )
                or ""
            ),
        "external_act_text":
            str(
                _legal_address_value(
                    occurrence,
                    "external_act_text",
                    "",
                )
                or ""
            ),
        "effective_scope_celex":
            str(
                _legal_address_value(
                    occurrence,
                    "effective_scope_celex",
                    "",
                )
                or ""
            ),
        "external_target_celex":
            str(
                _legal_address_value(
                    occurrence,
                    "external_target_celex",
                    "",
                )
                or ""
            ),
    }


def _select_legal_address_owner(
    occurrence,
    chunks: List[Dict],
) -> Dict:
    """Choose one deterministic fully-containing chunk for an occurrence."""
    source_start = int(
        _legal_address_value(
            occurrence,
            "char_start",
            -1,
        )
    )

    source_end = int(
        _legal_address_value(
            occurrence,
            "char_end",
            -1,
        )
    )

    candidates = []

    for chunk in chunks:
        metadata = chunk[
            "metadata"
        ]

        chunk_start = int(
            metadata[
                "source_char_start"
            ]
        )

        chunk_end = int(
            metadata[
                "source_char_end"
            ]
        )

        if not (
            chunk_start
            <= source_start
            and source_end
            <= chunk_end
        ):
            continue

        left_context = (
            source_start
            - chunk_start
        )

        right_context = (
            chunk_end
            - source_end
        )

        candidates.append(
            (
                min(
                    left_context,
                    right_context,
                ),
                left_context
                + right_context,
                -int(
                    metadata[
                        "chunk_index"
                    ]
                ),
                chunk,
            )
        )

    if not candidates:
        raise ValueError(
            "Legal-address occurrence has no fully containing chunk: "
            f"span=[{source_start}, {source_end})"
        )

    return max(
        candidates,
        key=lambda row: (
            row[
                0
            ],
            row[
                1
            ],
            row[
                2
            ],
        ),
    )[
        3
    ]


def chunk_document(
    doc: Dict,
    chunk_dict: Dict = config.CHUNK_DICT,
    *,
    legal_address_occurrences=None,
) -> List[Dict]:
    """Chunk a document and optionally project authoritative legal addresses."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_dict[
            "chunk_size"
        ],
        chunk_overlap=chunk_dict[
            "chunk_overlap"
        ],
        length_function=len,
        add_start_index=True,
    )

    source_text = str(
        doc.get(
            "text",
            "",
        )
        or ""
    )

    split_documents = splitter.create_documents(
        [
            source_text
        ]
    )

    chunks = []

    for index, split_document in enumerate(
        split_documents
    ):
        text = str(
            split_document.page_content
        )

        start = split_document.metadata.get(
            "start_index"
        )

        if not isinstance(
            start,
            int,
        ):
            raise ValueError(
                "Chunk splitter did not provide an integer start_index "
                f"for chunk {index}."
            )

        end = (
            start
            + len(
                text
            )
        )

        if (
            start < 0
            or end > len(
                source_text
            )
            or source_text[
                start:
                end
            ]
            != text
        ):
            raise ValueError(
                "Chunk source provenance mismatch "
                f"for chunk {index}: [{start}, {end})."
            )

        chunks.append(
            {
                "text":
                    text,
                "text_length":
                    len(
                        text
                    ),
                "metadata": {
                    **doc.get(
                        "metadata",
                        {},
                    ),
                    "chunk_index":
                        index,
                    "chunk_total":
                        len(
                            split_documents
                        ),
                    "source_char_start":
                        start,
                    "source_char_end":
                        end,
                    "legal_address_occurrences":
                        [],
                },
            }
        )

    if legal_address_occurrences is None:
        return chunks

    for occurrence in legal_address_occurrences:
        source_start = int(
            _legal_address_value(
                occurrence,
                "char_start",
                -1,
            )
        )

        source_end = int(
            _legal_address_value(
                occurrence,
                "char_end",
                -1,
            )
        )

        matched_text = str(
            _legal_address_value(
                occurrence,
                "matched_text",
                "",
            )
            or ""
        )

        if (
            source_start < 0
            or source_end < source_start
            or source_end > len(
                source_text
            )
            or source_text[
                source_start:
                source_end
            ]
            != matched_text
        ):
            raise ValueError(
                "Legal-address source span mismatch: "
                f"[{source_start}, {source_end}) "
                f"matched_text={matched_text!r}"
            )

        owner = _select_legal_address_owner(
            occurrence,
            chunks,
        )

        owner_start = int(
            owner[
                "metadata"
            ][
                "source_char_start"
            ]
        )

        payload = _serialize_legal_address_occurrence(
            occurrence,
            chunk_start=owner_start,
        )

        local_start = int(
            payload[
                "chunk_char_start"
            ]
        )

        local_end = int(
            payload[
                "chunk_char_end"
            ]
        )

        if owner[
            "text"
        ][
            local_start:
            local_end
        ] != matched_text:
            raise ValueError(
                "Legal-address chunk-local span mismatch: "
                f"chunk={owner['metadata']['chunk_index']} "
                f"local=[{local_start}, {local_end})"
            )

        owner[
            "metadata"
        ][
            "legal_address_occurrences"
        ].append(
            payload
        )

    return chunks



_STAGE3_LEVEL_KEY_RE = re.compile(
    r"^level\s+(?P<level>\d+)$",
    re.IGNORECASE,
)

_STAGE3_STRUCTURE_HEADING_RE = re.compile(
    r"""
    ^
    (?P<kind>
        PART
        |
        TITLE
        |
        CHAPTER
        |
        SECTION
        |
        SUB[\s-]*SECTION
    )
    \s*
    (?:[-–—]\s*)?
    (?P<identifier>
        \d+[A-Za-z]?
        |
        [IVXLCDM]+[A-Za-z]?
        |
        [A-Za-z]+
    )
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

_STAGE3_ROMAN_RE = re.compile(
    r"^[IVXLCDM]+$",
    re.IGNORECASE,
)

_STAGE3_PART_WORDS = {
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
    "ELEVEN": "11",
    "TWELVE": "12",
}


def _strip_stage3_heading_title(value: str) -> str:
    """Remove duplicated Stage3 heading title/suffix, preserving the label."""
    raw = str(value or "").strip()

    if " : " not in raw:
        return raw

    left, right = raw.split(
        " : ",
        1,
    )

    left = left.strip()
    right = right.strip()

    if (
        right
        and left.casefold().endswith(
            right.casefold()
        )
    ):
        return left[
            : len(left) - len(right)
        ].rstrip()

    if not right:
        return left

    position = left.casefold().rfind(
        right.casefold()
    )

    if position < 0:
        return left

    trailing = left[
        position + len(right):
    ].strip()

    if (
        len(trailing) < 2
        or not trailing.startswith("(")
        or not trailing.endswith(")")
    ):
        return left

    depth = 0

    for index, char in enumerate(trailing):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1

            if depth < 0:
                return left

        if (
            depth == 0
            and index != len(trailing) - 1
        ):
            return left

    if depth != 0:
        return left

    return left[
        : position
    ].rstrip()


def _canonical_stage3_structure_kind(value: str) -> str:
    """Return the canonical legal-division kind used by legal_addresses."""
    text = re.sub(
        r"[^A-Za-z]",
        "",
        str(value or ""),
    ).upper()

    if text == "SUBSECTION":
        return "SUBSECTION"

    return text


def _stage3_roman_to_int(value: str) -> Optional[int]:
    """Convert a Roman numeral used in a Stage3 structural heading."""
    text = str(value or "").upper()

    if not _STAGE3_ROMAN_RE.fullmatch(text):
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

    for char in reversed(text):
        current = values[char]

        if current < previous:
            total -= current
        else:
            total += current
            previous = current

    return total if total > 0 else None


def _normalize_stage3_structure_identifier(
    kind: str,
    value: str,
) -> str:
    """Normalize one Stage3 structural identifier."""
    text = str(value or "").strip().upper()

    numeric = re.fullmatch(
        r"0*(\d+)([A-Z]?)",
        text,
    )

    if numeric is not None:
        return (
            str(int(numeric.group(1)))
            + numeric.group(2)
        )

    if kind == "PART":
        if text in _STAGE3_PART_WORDS:
            return _STAGE3_PART_WORDS[text]

        roman = _stage3_roman_to_int(text)

        if roman is not None:
            return str(roman)

    return text


def _parse_stage3_structure_heading(
    value: str,
) -> Optional[Tuple[str, str]]:
    """Parse one persisted Stage3 ``level N`` heading."""
    label = _strip_stage3_heading_title(
        value
    )

    match = _STAGE3_STRUCTURE_HEADING_RE.match(
        label
    )

    if match is None:
        return None

    kind = _canonical_stage3_structure_kind(
        match.group("kind")
    )

    identifier = _normalize_stage3_structure_identifier(
        kind,
        match.group("identifier"),
    )

    return (
        kind,
        identifier,
    )


def _stage3_structure_path_id(
    path: Tuple[Tuple[str, str], ...],
) -> str:
    """Serialize one Stage3 hierarchy path for legal-address context."""
    return "/".join(
        f"{kind.casefold()}={identifier}"
        for kind, identifier in path
    )


def _is_stage3_article_document(
    doc: Dict,
) -> bool:
    """Return whether a Stage3 document represents an Article."""
    metadata = doc.get(
        "metadata",
        {},
    )

    if not isinstance(
        metadata,
        dict,
    ):
        return False

    return str(
        metadata.get(
            "content_type",
            "article",
        )
        or "article"
    ).casefold() == "article"


def _build_stage3_legal_address_contexts(
    docs: List[Dict],
    json_path: Path,
) -> Tuple[
    Dict[int, str],
    Dict[str, Tuple[str, ...]],
]:
    """Reconstruct legal-address structure context from Stage3 metadata only.

    ``source_path`` is stored by document index, so legal Article-number
    collisions do not conflate document-local structure context. Stage3
    object identity is guarded by ``metadata.id``; ``active_paths`` remains
    grouped by source CELEX, keeping reconstruction generic even if one input
    file contains more than one act.
    """
    source_path_by_index: Dict[int, str] = {}
    active_nodes_by_celex: Dict[
        str,
        Set[Tuple[Tuple[str, str], ...]],
    ] = {}

    seen_stage3_ids: Set[str] = set()

    for index, doc in enumerate(docs):
        if not isinstance(
            doc,
            dict,
        ):
            raise ValueError(
                f"Stage3 document {index} is not a mapping."
            )

        if not _is_stage3_article_document(
            doc
        ):
            continue

        metadata = doc.get(
            "metadata",
            {},
        )

        if not isinstance(
            metadata,
            dict,
        ):
            raise ValueError(
                f"Stage3 Article document {index} has invalid metadata."
            )

        stage3_id = str(
            metadata.get(
                "id",
                "",
            )
            or ""
        ).strip()

        if not stage3_id:
            raise ValueError(
                f"Stage3 Article document {index} has no metadata.id."
            )

        if stage3_id in seen_stage3_ids:
            raise ValueError(
                "Duplicate Stage3 metadata.id while building "
                f"legal-address context: {stage3_id!r}"
            )

        seen_stage3_ids.add(
            stage3_id
        )

        source_celex = _source_celex_from_document(
            doc,
            json_path,
        )

        source_article = _source_article_from_document(
            doc
        )

        if not source_celex:
            raise ValueError(
                f"Stage3 Article document {index} has no source CELEX."
            )

        if not source_article:
            raise ValueError(
                f"Stage3 Article document {index} has no Article identifier."
            )

        levels = []

        for key, value in metadata.items():
            match = _STAGE3_LEVEL_KEY_RE.fullmatch(
                str(key).strip()
            )

            if match is None:
                continue

            levels.append(
                (
                    int(
                        match.group(
                            "level"
                        )
                    ),
                    str(
                        value
                        or ""
                    ),
                )
            )

        levels.sort()

        path_parts = []

        for level, raw in levels:
            parsed = _parse_stage3_structure_heading(
                raw
            )

            if parsed is None:
                raise ValueError(
                    "Unable to parse Stage3 structure heading "
                    f"for CELEX={source_celex!r}, "
                    f"Article={source_article!r}, "
                    f"level={level}, raw={raw!r}."
                )

            path_parts.append(
                parsed
            )

        path = tuple(
            path_parts
        )

        source_path_by_index[
            index
        ] = _stage3_structure_path_id(
            path
        )

        active_nodes = active_nodes_by_celex.setdefault(
            source_celex,
            set(),
        )

        for path_index in range(
            len(path)
        ):
            active_nodes.add(
                tuple(
                    path[
                        : path_index + 1
                    ]
                )
            )

    active_paths_by_celex = {
        source_celex:
            tuple(
                sorted(
                    _stage3_structure_path_id(
                        path
                    )
                    for path
                    in active_nodes
                )
            )
        for source_celex, active_nodes
        in active_nodes_by_celex.items()
    }

    return (
        source_path_by_index,
        active_paths_by_celex,
    )


def _extract_stage3_legal_address_occurrences(
    doc: Dict,
    *,
    json_path: Path,
    source_path: str,
    active_paths: Tuple[str, ...],
):
    """Extract authoritative contextual legal addresses for one Article."""
    source_text = str(
        doc.get(
            "text",
            "",
        )
        or ""
    )

    source_celex = _source_celex_from_document(
        doc,
        json_path,
    )

    source_article = _source_article_from_document(
        doc
    )

    return legal_addresses.extract_internal_reference_occurrences(
        source_text,
        source_celex=source_celex,
        source_article=source_article,
        legal_scopes=doc.get(
            "legal_scopes",
            [],
        ),
        structure_context={
            "source_path":
                source_path,
            "active_paths":
                active_paths,
        },
    )


def chunk_json_file(
    json_path: str | Path,
    output_path: Optional[str | Path] = None,
) -> List[Dict]:
    json_path = Path(json_path)
    docs = json.loads(
        json_path.read_text(
            encoding="utf-8"
        )
    )

    if not isinstance(
        docs,
        list,
    ):
        raise ValueError(
            f"Stage3 JSON must contain a document list: {json_path}"
        )

    (
        source_path_by_index,
        active_paths_by_celex,
    ) = _build_stage3_legal_address_contexts(
        docs,
        json_path,
    )

    all_chunks = []

    for index, doc in enumerate(docs):
        if not isinstance(
            doc,
            dict,
        ):
            raise ValueError(
                f"Stage3 document {index} is not a mapping."
            )

        if not _is_stage3_article_document(
            doc
        ):
            all_chunks.extend(
                chunk_document(
                    doc
                )
            )
            continue

        source_celex = _source_celex_from_document(
            doc,
            json_path,
        )

        source_path = source_path_by_index[
            index
        ]

        active_paths = active_paths_by_celex.get(
            source_celex,
            (),
        )

        occurrences = _extract_stage3_legal_address_occurrences(
            doc,
            json_path=json_path,
            source_path=source_path,
            active_paths=active_paths,
        )

        all_chunks.extend(
            chunk_document(
                doc,
                legal_address_occurrences=occurrences,
            )
        )

    output_path = (
        Path(output_path)
        if output_path is not None
        else json_path.with_name(
            json_path.stem
            + "_chunked.json"
        )
    )

    output_path.write_text(
        json.dumps(
            all_chunks,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print(
        f"[chunking] {len(docs)} élément(s) -> "
        f"{len(all_chunks)} chunk(s) -> {output_path}"
    )

    return all_chunks



def chunk_all_json_files(data_path: str | Path) -> Dict[str, int]:
    data_path = Path(data_path)
    summary: Dict[str, int] = {}

    if not data_path.exists():
        return summary

    for reg_dir in sorted(p for p in data_path.iterdir() if p.is_dir()):
        json_dir = reg_dir / "json"
        if not json_dir.is_dir():
            continue

        for json_file in json_dir.glob("*.json"):
            if json_file.name.endswith("_chunked.json"):
                continue

            chunks = chunk_json_file(json_file)
            summary[reg_dir.name] = summary.get(reg_dir.name, 0) + len(chunks)

    return summary


def _parse_celex_string(
    celex_str: str,
) -> Optional[Tuple[str, int, int]]:
    """Parse the legacy Stage4 explicit-CELEX tuple format.

    This helper remains public-by-convention for backward compatibility.
    Canonical legal-reference parsing is implemented in
    modules.legal_references.
    """
    match = re.fullmatch(
        r"3(\d{4})(R|L|D)(\d+)",
        celex_str,
        re.IGNORECASE,
    )
    if not match:
        return None

    return (
        _CODE_TO_TYPE[match.group(2).upper()],
        int(match.group(1)),
        int(match.group(3)),
    )


def _source_celex_from_document(
    doc: Dict,
    json_path: Path,
) -> str:
    """Resolve the source CELEX used for self-reference detection.

    Stage3 normally stores CELEX in document metadata. The parent regulation
    directory is used only as a fallback for older JSON artifacts that do not
    carry that metadata.
    """
    metadata = doc.get("metadata", {})

    if isinstance(metadata, dict):
        for key in (
            "celex",
            "CELEX",
            "Celex",
        ):
            value = metadata.get(key)

            if value:
                return str(value).strip()

    # Expected layout:
    #   <data_path>/<regulation_id>/json/<file>.json
    try:
        regulation_id = json_path.parent.parent.name
    except IndexError:
        return ""

    if legal_references.canonicalize_celex(regulation_id):
        return regulation_id

    return ""


def _source_article_from_document(
    doc: Dict,
) -> str:
    """Return the best available source Article identifier for provenance."""
    metadata = doc.get("metadata", {})

    if not isinstance(metadata, dict):
        return ""

    for key in (
        "Article_number",
        "article_number",
        "Article",
        "article",
    ):
        value = metadata.get(key)

        if value is not None and str(value).strip():
            return str(value).strip()

    return ""


def extract_external_reference_occurrences(
    json_path: str | Path,
    *,
    include_self_references: bool = False,
) -> List[legal_references.LegalReferenceOccurrence]:
    """Extract legal-reference occurrences from one Stage3 JSON file.

    Every returned occurrence preserves:
    - source CELEX;
    - source Article;
    - TITLE/BODY provenance;
    - matched text and exact character span;
    - canonical target CELEX;
    - detection pattern.

    By default, self-references are excluded because this API is intended for
    Stage4 external-reference discovery. Callers that need a complete legal
    provenance inventory may set ``include_self_references=True``.

    No network access is performed here.
    """
    json_path = Path(json_path)
    docs = json.loads(
        json_path.read_text(
            encoding="utf-8"
        )
    )

    occurrences: List[
        legal_references.LegalReferenceOccurrence
    ] = []

    for doc in docs:
        text = str(
            doc.get(
                "text",
                "",
            )
            or ""
        )

        source_celex = _source_celex_from_document(
            doc,
            json_path,
        )

        source_article = _source_article_from_document(
            doc
        )

        document_occurrences = (
            legal_references.extract_reference_occurrences(
                text,
                source_celex=source_celex,
                source_article=source_article,
            )
        )

        for occurrence in document_occurrences:
            if (
                occurrence.is_self_reference
                and not include_self_references
            ):
                continue

            occurrences.append(
                occurrence
            )

    return occurrences


def extract_external_references(
    json_path: str | Path,
) -> Set[Tuple[str, int, int]]:
    """Return deduplicated external acquisition targets from one JSON file.

    The public return type is intentionally unchanged from the pre-P1-01
    Stage4 API: ``Set[Tuple[str, int, int]]``.

    Detection is now delegated to the validated legal-reference engine, which
    adds natural legal citations, canonical CELEX resolution, legacy Directive
    support and self-reference filtering.
    """
    occurrences = extract_external_reference_occurrences(
        json_path
    )

    return legal_references.external_target_tuples(
        occurrences
    )


def collect_all_references(
    data_path: str | Path,
) -> Set[Tuple[str, int, int]]:
    data_path = Path(data_path)
    refs: Set[Tuple[str, int, int]] = set()

    if not data_path.exists():
        return refs

    for reg_dir in data_path.iterdir():
        json_dir = reg_dir / "json"
        if not json_dir.is_dir():
            continue

        for json_file in json_dir.glob("*.json"):
            if json_file.name.endswith("_chunked.json"):
                continue
            refs.update(extract_external_references(json_file))

    return refs


def _tuple_to_celex(doc_tuple: Tuple[str, int, int]) -> str:
    doc_type, year, number = doc_tuple
    code = {
        "Regulation": "R",
        "Directive": "L",
        "Decision": "D",
    }[doc_type]
    return f"3{int(year):04d}{code}{int(number):04d}"


def _known_regulation_ids(data_path: str | Path) -> Set[str]:
    data_path = Path(data_path)
    if not data_path.exists():
        return set()
    return {p.name for p in data_path.iterdir() if p.is_dir()}


def run_recursive_references(
    proxies: Optional[dict] = None,
    max_depth: int = config.MAX_DEPTH,
) -> Dict[str, object]:
    data_path = config.DATA_PATH / config.INPUTS_FOLDER
    summary = {}

    for depth in range(1, max_depth):
        all_refs = collect_all_references(data_path)
        known_ids = _known_regulation_ids(data_path)

        new_refs = [
            ref
            for ref in sorted(all_refs)
            if _tuple_to_celex(ref) not in known_ids
        ]

        if not new_refs:
            print(f"[chunking] Plus de nouvelle référence au niveau {depth + 1}.")
            break

        downloaded = 0
        for ref in new_refs:
            if eli_scraper.scrape_from_tuple(
                ref,
                proxies=proxies,
                output_path=data_path,
            ):
                downloaded += 1

        new_ids = [
            _tuple_to_celex(ref)
            for ref in new_refs
            if (data_path / _tuple_to_celex(ref)).is_dir()
        ]

        parse_summary = xml_parser.process_all_regulations_parallel(
            data_path,
            regulation_ids=new_ids,
        )
        parsed = sum(parse_summary.values())

        chunk_count = 0
        for reg_id in new_ids:
            json_dir = data_path / reg_id / "json"
            if not json_dir.is_dir():
                continue

            for json_file in json_dir.glob("*.json"):
                if json_file.name.endswith("_chunked.json"):
                    continue
                chunk_count += len(chunk_json_file(json_file))

        summary[f"depth_{depth + 1}"] = {
            "new_references": len(new_refs),
            "downloaded": downloaded,
            "parsed": parsed,
            "chunks": chunk_count,
        }

    return summary


def run() -> Dict:
    data_path = config.DATA_PATH / config.INPUTS_FOLDER
    initial = chunk_all_json_files(data_path)
    recursive = run_recursive_references(
        proxies=config.PROXIES,
        max_depth=config.MAX_DEPTH,
    )
    return {"initial_chunks": initial, "recursive": recursive}
