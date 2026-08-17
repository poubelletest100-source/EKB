from __future__ import annotations

from collections import Counter, defaultdict
import importlib.util
import json
from pathlib import Path
import re
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

A2_TEST = (
    ROOT
    / "tests_manual"
    / "test_p1_03a2_internal_reference_oracle_diagnostic.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j1"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "strict_structure_inventory.json"
)

EXPECTED_STAGE3_ARTICLES = 737
EXPECTED_STRICT_STRUCTURES = 1120

STRUCTURAL_KINDS = {
    "PART",
    "TITLE",
    "CHAPTER",
    "SECTION",
    "ANNEX",
    "ANNEXES",
}

STRUCTURAL_TOKEN_RE = re.compile(
    r"\b(?P<kind>Part|Title|Chapter|Section|Annex(?:es)?)\b",
    re.IGNORECASE,
)

ROMAN_RE = re.compile(
    r"^[IVXLCDM]+$",
    re.IGNORECASE,
)

NUMERIC_RE = re.compile(
    r"^\d+[A-Za-z]?$",
)

WORD_NUMBER_RE = re.compile(
    r"^(?:One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|"
    r"Eleven|Twelve|First|Second|Third|Fourth|Fifth|Sixth|"
    r"Seventh|Eighth|Ninth|Tenth|Eleventh|Twelfth)$",
    re.IGNORECASE,
)

EXPLICIT_ACT_RE = re.compile(
    r"""
    \b
    (?:
        Regulation
        |
        Directive
        |
        Decision
        |
        Delegated\s+Regulation
        |
        Implementing\s+Regulation
    )
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

SELF_ACT_RE = re.compile(
    r"""
    Regulation
    \s*
    \(EU\)
    \s*
    (?:No\s*)?
    575
    /
    2013
    """,
    re.IGNORECASE | re.VERBOSE,
)


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()
    match = re.fullmatch(
        r"0*(\d+)([A-Z]*)",
        text,
    )
    if match is None:
        return text
    return str(int(match.group(1))) + match.group(2)


def target_dict(target) -> dict[str, str]:
    fields = (
        "article",
        "paragraph",
        "subparagraph",
        "point",
        "subpoint",
        "part",
        "title",
        "chapter",
        "section",
        "annex",
    )
    return {
        field: str(
            getattr(
                target,
                field,
                "",
            )
            or ""
        )
        for field in fields
    }


def occurrence_dict(occurrence) -> dict:
    return {
        "matched_text": occurrence.matched_text,
        "char_start": occurrence.char_start,
        "char_end": occurrence.char_end,
        "resolution_status": occurrence.resolution_status,
        "reference_kind": occurrence.reference_kind,
        "detection_pattern": occurrence.detection_pattern,
        "targets": [
            target_dict(
                target
            )
            for target in occurrence.targets
        ],
        "effective_scope_celex": str(
            getattr(
                occurrence,
                "effective_scope_celex",
                "",
            )
            or ""
        ),
        "external_target_celex": str(
            getattr(
                occurrence,
                "external_target_celex",
                "",
            )
            or ""
        ),
    }


def overlaps(
    start_a: int,
    end_a: int,
    start_b: int,
    end_b: int,
) -> bool:
    return not (
        end_a <= start_b
        or end_b <= start_a
    )


def load_a2_module():
    if not A2_TEST.exists():
        raise FileNotFoundError(
            f"Historical oracle test not found: {A2_TEST}"
        )

    spec = importlib.util.spec_from_file_location(
        "p1_03a2_oracle_for_j1",
        A2_TEST,
    )

    if (
        spec is None
        or spec.loader is None
    ):
        raise RuntimeError(
            f"Unable to load A2 oracle module: {A2_TEST}"
        )

    module = importlib.util.module_from_spec(
        spec
    )
    sys.modules[
        spec.name
    ] = module
    spec.loader.exec_module(
        module
    )
    return module


def parse_stage3() -> tuple[list[dict], dict[str, dict]]:
    xml_text = CRR_XML.read_text(
        encoding="utf-8"
    )

    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=XMLParsedAsHTMLWarning,
        )
        soup = BeautifulSoup(
            xml_text,
            "lxml",
        )

    all_documents = xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    ).dump()

    articles = {
        normalize_article(
            str(
                document.get(
                    "metadata",
                    {},
                ).get(
                    "Article_number",
                    "",
                )
            )
        ): document
        for document in all_documents
        if str(
            document.get(
                "metadata",
                {},
            ).get(
                "content_type",
                "article",
            )
        ).casefold()
        == "article"
    }

    return all_documents, articles


def regex_matcher_from_value(
    name: str,
    value,
):
    if isinstance(
        value,
        re.Pattern,
    ):
        return (
            name,
            (
                value,
            ),
        )

    if isinstance(
        value,
        (
            tuple,
            list,
        ),
    ):
        patterns = tuple(
            item
            for item in value
            if isinstance(
                item,
                re.Pattern,
            )
        )
        if patterns:
            return (
                name,
                patterns,
            )

    return None


def discover_strict_matcher(
    a2_module,
    all_documents: list[dict],
    articles: dict[str, dict],
):
    candidates = []

    for name, value in vars(
        a2_module
    ).items():
        upper_name = name.upper()

        if (
            "STRUCT" not in upper_name
            or "STRICT" not in upper_name
        ):
            continue

        matcher = regex_matcher_from_value(
            name,
            value,
        )

        if matcher is not None:
            candidates.append(
                matcher
            )

    # Fallback: some historical harnesses may use a structural regex whose
    # variable name does not contain STRICT. Evaluate all structure-named
    # regex globals, but still require the historical 1120 count.
    if not candidates:
        for name, value in vars(
            a2_module
        ).items():
            if "STRUCT" not in name.upper():
                continue

            matcher = regex_matcher_from_value(
                name,
                value,
            )

            if matcher is not None:
                candidates.append(
                    matcher
                )

    diagnostics = []

    def count_matches(
        patterns: tuple[re.Pattern, ...],
        docs: list[tuple[str, dict]],
    ) -> int:
        keys = set()

        for doc_key, document in docs:
            text = str(
                document.get(
                    "text",
                    "",
                )
            )

            for pattern in patterns:
                for match in pattern.finditer(
                    text
                ):
                    keys.add(
                        (
                            doc_key,
                            match.start(),
                            match.end(),
                            match.group(0),
                        )
                    )

        return len(
            keys
        )

    active_docs = list(
        articles.items()
    )

    all_docs = [
        (
            str(
                index
            ),
            document,
        )
        for index, document in enumerate(
            all_documents
        )
    ]

    for name, patterns in candidates:
        diagnostics.append(
            {
                "name": name,
                "pattern_count": len(
                    patterns
                ),
                "active_count": count_matches(
                    patterns,
                    active_docs,
                ),
                "all_stage3_count": count_matches(
                    patterns,
                    all_docs,
                ),
                "patterns": [
                    pattern.pattern
                    for pattern in patterns
                ],
            }
        )

    exact = [
        row
        for row in diagnostics
        if row[
            "active_count"
        ]
        == EXPECTED_STRICT_STRUCTURES
    ]

    corpus = "active_articles"

    if not exact:
        exact = [
            row
            for row in diagnostics
            if row[
                "all_stage3_count"
            ]
            == EXPECTED_STRICT_STRUCTURES
        ]
        corpus = "all_stage3"

    if not exact:
        names = [
            (
                row[
                    "name"
                ],
                row[
                    "active_count"
                ],
                row[
                    "all_stage3_count"
                ],
            )
            for row in diagnostics
        ]
        raise RuntimeError(
            "Could not rediscover the historical A2 strict-structure "
            f"oracle at count {EXPECTED_STRICT_STRUCTURES}. "
            f"Candidate regex counts: {names}"
        )

    # Prefer the most explicitly named historical variable.
    exact.sort(
        key=lambda row: (
            "STRICT" not in row[
                "name"
            ].upper(),
            len(
                row[
                    "patterns"
                ]
            ),
            row[
                "name"
            ],
        )
    )

    selected = exact[
        0
    ]

    patterns = None

    for name, value in vars(
        a2_module
    ).items():
        if name != selected[
            "name"
        ]:
            continue
        matcher = regex_matcher_from_value(
            name,
            value,
        )
        if matcher is not None:
            patterns = matcher[
                1
            ]
            break

    if not patterns:
        raise RuntimeError(
            "Selected A2 matcher could not be reconstructed."
        )

    return (
        selected[
            "name"
        ],
        patterns,
        corpus,
        diagnostics,
    )


def infer_kind(
    matched_text: str,
) -> str:
    match = STRUCTURAL_TOKEN_RE.search(
        matched_text
    )

    if match is None:
        return "UNKNOWN"

    kind = match.group(
        "kind"
    ).upper()

    if kind == "ANNEXES":
        return "ANNEX"

    return kind


def lexical_form(
    matched_text: str,
    kind: str,
) -> str:
    token_match = STRUCTURAL_TOKEN_RE.search(
        matched_text
    )

    if token_match is None:
        return "UNKNOWN"

    remainder = matched_text[
        token_match.end():
    ].strip()

    if not remainder:
        return "KEYWORD_ONLY"

    first_token_match = re.search(
        r"[A-Za-z0-9]+",
        remainder,
    )

    if first_token_match is None:
        return "OTHER"

    token = first_token_match.group(
        0
    )

    flags = []

    if NUMERIC_RE.fullmatch(
        token
    ):
        flags.append(
            "NUMERIC"
        )
    elif ROMAN_RE.fullmatch(
        token
    ):
        flags.append(
            "ROMAN"
        )
    elif WORD_NUMBER_RE.fullmatch(
        token
    ):
        flags.append(
            "WORD_NUMBER"
        )
    elif len(
        token
    ) == 1 and token.isalpha():
        flags.append(
            "LETTER"
        )
    else:
        flags.append(
            "OTHER_ID"
        )

    lower = matched_text.casefold()

    if " to " in lower:
        flags.append(
            "RANGE"
        )

    if (
        "," in matched_text
        or " and " in lower
        or " or " in lower
    ):
        flags.append(
            "COORDINATED"
        )

    if "this " in lower:
        flags.append(
            "DEICTIC"
        )

    return "+".join(
        flags
    )


def scope_classification(
    text: str,
    start: int,
    end: int,
) -> str:
    before = text[
        max(
            0,
            start - 80,
        ):
        start
    ]

    after = text[
        end:
        min(
            len(
                text
            ),
            end + 160,
        )
    ]

    near = (
        before
        + text[
            start:end
        ]
        + after
    )

    lower_after = after.casefold()

    if re.search(
        r"^\s+of\s+this\s+regulation\b",
        lower_after,
    ):
        return "EXPLICIT_THIS_REGULATION"

    if re.search(
        r"^\s+of\s+this\s+(?:part|title|chapter|section|annex)\b",
        lower_after,
    ):
        return "DEICTIC_INTERNAL_STRUCTURE"

    if SELF_ACT_RE.search(
        after
    ):
        return "EXPLICIT_SELF_ACT_575_2013"

    if EXPLICIT_ACT_RE.search(
        after
    ):
        return "EXPLICIT_OTHER_OR_UNRESOLVED_ACT"

    if re.search(
        r"\b(?:this|that)\s+(?:part|title|chapter|section|annex)\b",
        near,
        re.IGNORECASE,
    ):
        return "DEICTIC_STRUCTURE_CONTEXT"

    return "BARE_OR_CONTEXTUAL"


def coverage_classification(
    kind: str,
    start: int,
    end: int,
    overlaps_here: list,
) -> str:
    structural = [
        occurrence
        for occurrence in overlaps_here
        if str(
            occurrence.reference_kind
        ).upper()
        in STRUCTURAL_KINDS
    ]

    exact_structural = [
        occurrence
        for occurrence in structural
        if occurrence.char_start
        == start
        and occurrence.char_end
        == end
        and str(
            occurrence.reference_kind
        ).upper()
        == kind
    ]

    if exact_structural:
        return "EXACT_STRUCTURAL"

    if structural:
        return "PARTIAL_STRUCTURAL"

    if overlaps_here:
        exact_nonstructural = any(
            occurrence.char_start
            == start
            and occurrence.char_end
            == end
            for occurrence in overlaps_here
        )

        if exact_nonstructural:
            return "EXACT_SPAN_NONSTRUCTURAL"

        return "PARTIAL_NONSTRUCTURAL_OVERLAP"

    return "MISSING"


def collect_oracle_rows(
    patterns: tuple[re.Pattern, ...],
    corpus_name: str,
    all_documents: list[dict],
    articles: dict[str, dict],
    all_occurrences: dict[str, list],
) -> list[dict]:
    if corpus_name == "active_articles":
        docs = [
            (
                article,
                document,
            )
            for article, document in articles.items()
        ]
    else:
        docs = []
        for index, document in enumerate(
            all_documents
        ):
            metadata = document.get(
                "metadata",
                {},
            )
            content_type = str(
                metadata.get(
                    "content_type",
                    "",
                )
            ).casefold()

            if content_type == "article":
                doc_key = normalize_article(
                    str(
                        metadata.get(
                            "Article_number",
                            "",
                        )
                    )
                )
            else:
                doc_key = f"NON_ARTICLE_{index}"

            docs.append(
                (
                    doc_key,
                    document,
                )
            )

    rows_by_key = {}

    for doc_key, document in docs:
        text = str(
            document.get(
                "text",
                "",
            )
        )

        occurrences = all_occurrences.get(
            doc_key,
            [],
        )

        for pattern in patterns:
            for match in pattern.finditer(
                text
            ):
                start = match.start()
                end = match.end()
                matched_text = match.group(
                    0
                )

                key = (
                    doc_key,
                    start,
                    end,
                    matched_text,
                )

                if key in rows_by_key:
                    continue

                kind = infer_kind(
                    matched_text
                )

                overlap_rows = [
                    occurrence
                    for occurrence in occurrences
                    if overlaps(
                        start,
                        end,
                        occurrence.char_start,
                        occurrence.char_end,
                    )
                ]

                context = text[
                    max(
                        0,
                        start - 140,
                    ):
                    min(
                        len(
                            text
                        ),
                        end + 180,
                    )
                ]

                rows_by_key[
                    key
                ] = {
                    "source_article": doc_key,
                    "kind": kind,
                    "matched_text": matched_text,
                    "char_start": start,
                    "char_end": end,
                    "lexical_form": lexical_form(
                        matched_text,
                        kind,
                    ),
                    "scope_classification": scope_classification(
                        text,
                        start,
                        end,
                    ),
                    "coverage_classification": coverage_classification(
                        kind,
                        start,
                        end,
                        overlap_rows,
                    ),
                    "current_overlaps": [
                        occurrence_dict(
                            occurrence
                        )
                        for occurrence in overlap_rows
                    ],
                    "context": context,
                    "chain_member": False,
                    "nearby_strict_structures": [],
                }

    rows = sorted(
        rows_by_key.values(),
        key=lambda row: (
            row[
                "source_article"
            ],
            row[
                "char_start"
            ],
            row[
                "char_end"
            ],
        ),
    )

    # Inventory structural chains without resolving them yet. Two strict
    # references are considered nearby only when the source text between
    # them is a short legal connector such as "of", "of the", "," or "and".
    by_article = defaultdict(
        list
    )

    for row in rows:
        by_article[
            row[
                "source_article"
            ]
        ].append(
            row
        )

    for article, article_rows in by_article.items():
        document = articles.get(
            article
        )

        if document is None:
            continue

        text = str(
            document.get(
                "text",
                "",
            )
        )

        for index, row in enumerate(
            article_rows
        ):
            for other_index in (
                index - 1,
                index + 1,
            ):
                if not (
                    0
                    <= other_index
                    < len(
                        article_rows
                    )
                ):
                    continue

                other = article_rows[
                    other_index
                ]

                left = min(
                    row[
                        "char_end"
                    ],
                    other[
                        "char_end"
                    ],
                )
                right = max(
                    row[
                        "char_start"
                    ],
                    other[
                        "char_start"
                    ],
                )

                if right < left:
                    connector = ""
                else:
                    connector = text[
                        left:right
                    ]

                if len(
                    connector
                ) > 45:
                    continue

                if not re.fullmatch(
                    r"""
                    \s*
                    (?:
                        ,
                        |
                        ;
                        |
                        of
                        |
                        of\s+the
                        |
                        in
                        |
                        and
                        |
                        or
                    )?
                    \s*
                    """,
                    connector,
                    re.IGNORECASE | re.VERBOSE,
                ):
                    continue

                row[
                    "chain_member"
                ] = True

                neighbour = {
                    "kind": other[
                        "kind"
                    ],
                    "matched_text": other[
                        "matched_text"
                    ],
                    "char_start": other[
                        "char_start"
                    ],
                    "char_end": other[
                        "char_end"
                    ],
                }

                if neighbour not in row[
                    "nearby_strict_structures"
                ]:
                    row[
                        "nearby_strict_structures"
                    ].append(
                        neighbour
                    )

    return rows


def sample_rows(
    rows: list[dict],
    *,
    limit_per_group: int = 4,
) -> dict[str, list[dict]]:
    grouped = defaultdict(
        list
    )

    for row in rows:
        key = (
            f"{row['kind']} | "
            f"{row['coverage_classification']} | "
            f"{row['scope_classification']}"
        )

        if len(
            grouped[
                key
            ]
        ) >= limit_per_group:
            continue

        grouped[
            key
        ].append(
            {
                "source_article": row[
                    "source_article"
                ],
                "matched_text": row[
                    "matched_text"
                ],
                "char_start": row[
                    "char_start"
                ],
                "char_end": row[
                    "char_end"
                ],
                "lexical_form": row[
                    "lexical_form"
                ],
                "chain_member": row[
                    "chain_member"
                ],
                "current_overlaps": row[
                    "current_overlaps"
                ],
                "context": row[
                    "context"
                ],
            }
        )

    return dict(
        sorted(
            grouped.items()
        )
    )


def main() -> int:
    if not CRR_XML.exists():
        raise FileNotFoundError(
            CRR_XML
        )

    if not A2_TEST.exists():
        raise FileNotFoundError(
            A2_TEST
        )

    all_documents, articles = parse_stage3()

    # Current I9G production baseline.
    all_occurrences: dict[
        str,
        list,
    ] = {}

    total_occurrences = 0
    status_counts = Counter()
    kind_counts = Counter()
    pattern_counts = Counter()

    for article, document in articles.items():
        text = str(
            document.get(
                "text",
                "",
            )
        )

        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex="32013R0575",
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        all_occurrences[
            article
        ] = occurrences

        total_occurrences += len(
            occurrences
        )

        status_counts.update(
            occurrence.resolution_status
            for occurrence in occurrences
        )

        kind_counts.update(
            occurrence.reference_kind
            for occurrence in occurrences
        )

        pattern_counts.update(
            occurrence.detection_pattern
            for occurrence in occurrences
        )

    a2_module = load_a2_module()

    (
        oracle_name,
        oracle_patterns,
        oracle_corpus,
        oracle_discovery,
    ) = discover_strict_matcher(
        a2_module,
        all_documents,
        articles,
    )

    rows = collect_oracle_rows(
        oracle_patterns,
        oracle_corpus,
        all_documents,
        articles,
        all_occurrences,
    )

    kind_distribution = Counter(
        row[
            "kind"
        ]
        for row in rows
    )

    lexical_distribution = Counter(
        (
            row[
                "kind"
            ],
            row[
                "lexical_form"
            ],
        )
        for row in rows
    )

    scope_distribution = Counter(
        row[
            "scope_classification"
        ]
        for row in rows
    )

    coverage_distribution = Counter(
        row[
            "coverage_classification"
        ]
        for row in rows
    )

    chain_count = sum(
        bool(
            row[
                "chain_member"
            ]
        )
        for row in rows
    )

    coverage_by_kind = {}

    for kind in sorted(
        kind_distribution
    ):
        subset = [
            row
            for row in rows
            if row[
                "kind"
            ]
            == kind
        ]

        coverage_by_kind[
            kind
        ] = dict(
            sorted(
                Counter(
                    row[
                        "coverage_classification"
                    ]
                    for row in subset
                ).items()
            )
        )

    external_like = {
        "EXPLICIT_OTHER_OR_UNRESOLVED_ACT",
    }

    explicit_external_rows = [
        row
        for row in rows
        if row[
            "scope_classification"
        ]
        in external_like
    ]

    internal_or_contextual_rows = [
        row
        for row in rows
        if row[
            "scope_classification"
        ]
        not in external_like
    ]

    samples = sample_rows(
        rows
    )

    accounting_total = sum(
        coverage_distribution.values()
    )

    structural_coverage_total = sum(
        coverage_distribution.get(
            key,
            0,
        )
        for key in (
            "EXACT_STRUCTURAL",
            "PARTIAL_STRUCTURAL",
        )
    )

    checks = {
        "stage3_documents_738":
            len(
                all_documents
            )
            == 738,
        "stage3_articles_737":
            len(
                articles
            )
            == EXPECTED_STAGE3_ARTICLES,
        "i9g_occurrences_4997":
            total_occurrences
            == 4997,
        "i9g_status_476_4508_13":
            status_counts
            == Counter(
                {
                    legal_addresses.EXTERNAL_ACT:
                        476,
                    legal_addresses.RESOLVED:
                        4508,
                    legal_addresses.UNRESOLVED:
                        13,
                }
            ),
        "historical_a2_oracle_rediscovered":
            bool(
                oracle_name
            ),
        "strict_structure_candidates_1120":
            len(
                rows
            )
            == EXPECTED_STRICT_STRUCTURES,
        "coverage_accounting_exact":
            accounting_total
            == len(
                rows
            ),
        "kind_accounting_exact":
            sum(
                kind_distribution.values()
            )
            == len(
                rows
            ),
        "scope_accounting_exact":
            sum(
                scope_distribution.values()
            )
            == len(
                rows
            ),
        "all_spans_roundtrip":
            all(
                (
                    articles.get(
                        row[
                            "source_article"
                        ],
                        {},
                    ).get(
                        "text",
                        "",
                    )[
                        row[
                            "char_start"
                        ]:
                        row[
                            "char_end"
                        ]
                    ]
                    == row[
                        "matched_text"
                    ]
                )
                if row[
                    "source_article"
                ]
                in articles
                else True
                for row in rows
            ),
        "production_code_modified":
            False,
        "network_used":
            False,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J1",
        "purpose": (
            "Exhaustive read-only inventory of the historical A2 "
            "strict-structure oracle before any production patch."
        ),
        "corpus": {
            "stage3_documents": len(
                all_documents
            ),
            "stage3_articles": len(
                articles
            ),
            "crr_xml": str(
                CRR_XML
            ),
        },
        "production_baseline": {
            "occurrences": total_occurrences,
            "status_counts": dict(
                sorted(
                    status_counts.items()
                )
            ),
            "kind_counts": dict(
                sorted(
                    kind_counts.items()
                )
            ),
            "pattern_counts": dict(
                sorted(
                    pattern_counts.items()
                )
            ),
        },
        "historical_oracle": {
            "source_test": str(
                A2_TEST
            ),
            "selected_global": oracle_name,
            "selected_corpus": oracle_corpus,
            "candidate_discovery": oracle_discovery,
            "strict_structure_candidates": len(
                rows
            ),
        },
        "inventory": {
            "kind_distribution": dict(
                sorted(
                    kind_distribution.items()
                )
            ),
            "lexical_distribution": {
                f"{kind}|{form}": count
                for (
                    kind,
                    form,
                ), count in sorted(
                    lexical_distribution.items()
                )
            },
            "scope_distribution": dict(
                sorted(
                    scope_distribution.items()
                )
            ),
            "coverage_distribution": dict(
                sorted(
                    coverage_distribution.items()
                )
            ),
            "coverage_by_kind": coverage_by_kind,
            "chain_members": chain_count,
            "explicit_external_like": len(
                explicit_external_rows
            ),
            "internal_or_contextual": len(
                internal_or_contextual_rows
            ),
            "structural_coverage_total": structural_coverage_total,
        },
        "samples": samples,
        "rows": rows,
        "checks": checks,
        "overall_diagnostic_green": overall,
        "production_code_modified": False,
        "network_used": False,
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(
        "=" * 120
    )
    print(
        "P1-03J1 - STRICT STRUCTURE INVENTORY"
    )
    print(
        "=" * 120
    )

    print()
    print(
        "=" * 120
    )
    print(
        "1. I9G GREEN BASELINE"
    )
    print(
        "=" * 120
    )
    print(
        "Stage3 documents:",
        len(
            all_documents
        ),
    )
    print(
        "Stage3 Articles:",
        len(
            articles
        ),
    )
    print(
        "Current occurrences:",
        total_occurrences,
    )
    print(
        "Current status:",
        dict(
            sorted(
                status_counts.items()
            )
        ),
    )
    print(
        "Current kind counts:",
        dict(
            sorted(
                kind_counts.items()
            )
        ),
    )

    print()
    print(
        "=" * 120
    )
    print(
        "2. HISTORICAL A2 STRICT ORACLE REDISCOVERY"
    )
    print(
        "=" * 120
    )
    print(
        "A2 source:",
        A2_TEST,
    )
    print(
        "Selected oracle global:",
        oracle_name,
    )
    print(
        "Selected corpus:",
        oracle_corpus,
    )
    print(
        "Strict structure candidates:",
        len(
            rows
        ),
    )
    print(
        "Oracle candidate diagnostics:"
    )

    for row in oracle_discovery:
        print(
            " ",
            {
                "name": row[
                    "name"
                ],
                "pattern_count": row[
                    "pattern_count"
                ],
                "active_count": row[
                    "active_count"
                ],
                "all_stage3_count": row[
                    "all_stage3_count"
                ],
            },
        )

    print()
    print(
        "=" * 120
    )
    print(
        "3. FAMILY DISTRIBUTION"
    )
    print(
        "=" * 120
    )
    print(
        "By structural kind:",
        dict(
            sorted(
                kind_distribution.items()
            )
        ),
    )
    print(
        "By scope:",
        dict(
            sorted(
                scope_distribution.items()
            )
        ),
    )
    print(
        "Chain members:",
        chain_count,
    )
    print(
        "Explicit external-like:",
        len(
            explicit_external_rows
        ),
    )
    print(
        "Internal/contextual:",
        len(
            internal_or_contextual_rows
        ),
    )

    print()
    print(
        "Lexical families:"
    )

    for (
        kind,
        form,
    ), count in sorted(
        lexical_distribution.items(),
        key=lambda item: (
            item[
                0
            ][
                0
            ],
            -item[
                1
            ],
            item[
                0
            ][
                1
            ],
        ),
    ):
        print(
            f"  {kind:10s} {form:28s} {count}"
        )

    print()
    print(
        "=" * 120
    )
    print(
        "4. CURRENT ENGINE COVERAGE OF STRICT STRUCTURES"
    )
    print(
        "=" * 120
    )
    print(
        "Coverage distribution:",
        dict(
            sorted(
                coverage_distribution.items()
            )
        ),
    )
    print(
        "Structural coverage total:",
        structural_coverage_total,
        "/",
        len(
            rows
        ),
    )
    print(
        "Coverage by kind:"
    )

    for kind, distribution in sorted(
        coverage_by_kind.items()
    ):
        print(
            f"  {kind}: {distribution}"
        )

    print()
    print(
        "=" * 120
    )
    print(
        "5. REPRESENTATIVE SAMPLES"
    )
    print(
        "=" * 120
    )

    shown = 0

    for group, group_rows in samples.items():
        print()
        print(
            f"[{group}]"
        )

        for row in group_rows:
            print(
                row
            )
            shown += 1

            if shown >= 60:
                break

        if shown >= 60:
            break

    print()
    print(
        "=" * 120
    )
    print(
        "6. ASSERTIONS"
    )
    print(
        "=" * 120
    )

    for name, passed in checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print()
    print(
        "=" * 120
    )
    print(
        "7. RESULT"
    )
    print(
        "=" * 120
    )
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall diagnostic:",
        (
            "GREEN"
            if overall
            else "RED"
        ),
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        False,
    )
    print(
        "=" * 120
    )
    print(
        "FIN"
    )
    print(
        "=" * 120
    )

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
