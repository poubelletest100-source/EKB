from __future__ import annotations

from collections import Counter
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

I3_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03i3"
    / "subparagraph_safe_anchor_refinement.json"
)

OUT_DIR = ROOT / "tests_manual" / "test_p1_03i7"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "point_subparagraph_composition_inventory.json"


ORDINAL = (
    r"first|second|third|fourth|fifth|sixth|seventh|"
    r"eighth|ninth|tenth|eleventh|twelfth|last|penultimate"
)

POINT_TOKEN = (
    r"\([A-Za-z0-9ivxlcdmIVXLCDM]+\)"
    r"(?:\([A-Za-z0-9ivxlcdmIVXLCDM]+\))*"
)

POINT_EXPR = (
    rf"{POINT_TOKEN}"
    rf"(?:"
    rf"\s*(?:,|and|or|to|–|—|-)\s*"
    rf"{POINT_TOKEN}"
    rf")*"
)


POINT_BEFORE_SUBPARAGRAPH_RE = re.compile(
    rf"""
    \b
    points?
    \s+
    (?P<points>{POINT_EXPR})
    \s+
    of
    \s+
    (?:
        the
        \s+
    )?
    (?P<ordinal>{ORDINAL})
    \s+
    subparagraph
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)


SUBPARAGRAPH_BEFORE_POINT_RE = re.compile(
    rf"""
    \b
    (?:
        the
        \s+
    )?
    (?P<ordinal>{ORDINAL})
    \s+
    subparagraph
    \s*
    ,
    \s*
    points?
    \s+
    (?P<points>{POINT_EXPR})
    """,
    re.IGNORECASE | re.VERBOSE,
)


POINT_ATOM_RE = re.compile(
    r"\(([A-Za-z0-9ivxlcdmIVXLCDM]+)\)",
)


ORDINAL_NUMBER = {
    "FIRST": "1",
    "SECOND": "2",
    "THIRD": "3",
    "FOURTH": "4",
    "FIFTH": "5",
    "SIXTH": "6",
    "SEVENTH": "7",
    "EIGHTH": "8",
    "NINTH": "9",
    "TENTH": "10",
    "ELEVENTH": "11",
    "TWELFTH": "12",
}


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()

    match = re.fullmatch(
        r"0*(\d+)([A-Z]*)",
        text,
    )

    if match is None:
        return text

    return str(int(match.group(1))) + match.group(2)


def compact(text: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(text or ""),
    ).strip()


def parse_documents() -> dict[str, dict]:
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

    documents = xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    ).dump()

    return {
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
        for document in documents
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


def point_components(raw: str) -> list[dict]:
    tokens = re.findall(
        POINT_TOKEN,
        raw,
    )

    result = []

    for token in tokens:
        atoms = POINT_ATOM_RE.findall(
            token
        )

        result.append(
            {
                "raw":
                    token,

                "point":
                    atoms[0]
                    if atoms
                    else "",

                "subpoint":
                    atoms[1]
                    if len(atoms)
                    >= 2
                    else "",

                "deeper_atoms":
                    atoms[2:]
                    if len(atoms)
                    >= 3
                    else [],
            }
        )

    return result


def occurrence_summary(
    occurrence,
) -> dict:
    return {
        "matched_text":
            occurrence.matched_text,

        "char_start":
            occurrence.char_start,

        "char_end":
            occurrence.char_end,

        "resolution_status":
            occurrence.resolution_status,

        "reference_kind":
            occurrence.reference_kind,

        "detection_pattern":
            occurrence.detection_pattern,

        "targets":
            [
                target.canonical_id
                for target in occurrence.targets
            ],

        "effective_scope_celex":
            getattr(
                occurrence,
                "effective_scope_celex",
                "",
            ),

        "external_target_celex":
            getattr(
                occurrence,
                "external_target_celex",
                "",
            ),
    }


def main() -> int:
    print("=" * 120)
    print("P1-03I7 - POINT / SUBPARAGRAPH COMPOSITION INVENTORY")
    print("=" * 120)

    if not I3_JSON.exists():
        print(
            f"ERROR: I3 summary missing: {I3_JSON}"
        )
        return 2

    i3 = json.loads(
        I3_JSON.read_text(
            encoding="utf-8"
        )
    )

    all_safe_rows = [
        row
        for row in i3[
            "rows"
        ]
        if str(
            row.get(
                "classification",
                "",
            )
        ).startswith(
            "SAFE_"
        )
    ]

    safe_internal_rows = [
        row
        for row in all_safe_rows
        if not row.get(
            "external_target_celex"
        )
    ]

    safe_external_rows = [
        row
        for row in all_safe_rows
        if row.get(
            "external_target_celex"
        )
    ]

    documents = parse_documents()

    total_occurrences = 0
    status_counts = Counter()

    occurrences_by_article = {}

    for article, document in documents.items():
        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                str(
                    document.get(
                        "text",
                        "",
                    )
                ),
                source_celex="32013R0575",
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        occurrences_by_article[
            article
        ] = occurrences

        total_occurrences += len(
            occurrences
        )

        status_counts.update(
            occurrence.resolution_status
            for occurrence in occurrences
        )

    safe_rows_by_article = {}

    for row in all_safe_rows:
        safe_rows_by_article.setdefault(
            normalize_article(
                row[
                    "source_article"
                ]
            ),
            [],
        ).append(
            row
        )

    composite_rows = []

    unmatched_composites = []

    safe_row_match_counts = Counter()

    pattern_counts = Counter()

    for article, document in documents.items():
        text = str(
            document.get(
                "text",
                "",
            )
        )

        patterns = (
            (
                "POINT_BEFORE_SUBPARAGRAPH",
                POINT_BEFORE_SUBPARAGRAPH_RE,
            ),
            (
                "SUBPARAGRAPH_BEFORE_POINT",
                SUBPARAGRAPH_BEFORE_POINT_RE,
            ),
        )

        for pattern_name, pattern in patterns:
            for match in pattern.finditer(
                text
            ):
                pattern_counts[
                    pattern_name
                ] += 1

                safe_matches = [
                    row
                    for row in safe_rows_by_article.get(
                        article,
                        [],
                    )
                    if (
                        match.start()
                        <= int(
                            row[
                                "char_start"
                            ]
                        )
                        and int(
                            row[
                                "char_end"
                            ]
                        )
                        <= match.end()
                    )
                ]

                if not safe_matches:
                    unmatched_composites.append(
                        {
                            "source_article":
                                article,

                            "pattern":
                                pattern_name,

                            "matched_text":
                                match.group(
                                    0
                                ),

                            "char_start":
                                match.start(),

                            "char_end":
                                match.end(),

                            "context":
                                compact(
                                    text[
                                        max(
                                            0,
                                            match.start()
                                            - 160,
                                        ):
                                        min(
                                            len(
                                                text
                                            ),
                                            match.end()
                                            + 180,
                                        )
                                    ]
                                ),
                        }
                    )
                    continue

                for safe_row in safe_matches:
                    safe_key = (
                        article,
                        int(
                            safe_row[
                                "char_start"
                            ]
                        ),
                        int(
                            safe_row[
                                "char_end"
                            ]
                        ),
                    )

                    safe_row_match_counts[
                        safe_key
                    ] += 1

                    current_overlaps = [
                        occurrence_summary(
                            occurrence
                        )
                        for occurrence in occurrences_by_article[
                            article
                        ]
                        if overlaps(
                            occurrence.char_start,
                            occurrence.char_end,
                            match.start(),
                            match.end(),
                        )
                    ]

                    ordinal = str(
                        safe_row.get(
                            "ordinal",
                            "",
                        )
                    ).upper()

                    composite_rows.append(
                        {
                            "source_article":
                                article,

                            "safe_classification":
                                safe_row.get(
                                    "classification",
                                    "",
                                ),

                            "safe_is_external":
                                bool(
                                    safe_row.get(
                                        "external_target_celex"
                                    )
                                ),

                            "external_target_celex":
                                safe_row.get(
                                    "external_target_celex",
                                    "",
                                ),

                            "target_article":
                                safe_row.get(
                                    "target_article",
                                    "",
                                ),

                            "target_paragraph":
                                safe_row.get(
                                    "target_paragraph",
                                    "",
                                ),

                            "subparagraph_ordinal":
                                ordinal,

                            "subparagraph_number":
                                ORDINAL_NUMBER.get(
                                    ordinal,
                                    "",
                                ),

                            "pattern":
                                pattern_name,

                            "matched_text":
                                match.group(
                                    0
                                ),

                            "char_start":
                                match.start(),

                            "char_end":
                                match.end(),

                            "point_expression":
                                match.group(
                                    "points"
                                ),

                            "point_components":
                                point_components(
                                    match.group(
                                        "points"
                                    )
                                ),

                            "current_overlapping_occurrences":
                                current_overlaps,

                            "context":
                                compact(
                                    text[
                                        max(
                                            0,
                                            match.start()
                                            - 160,
                                        ):
                                        min(
                                            len(
                                                text
                                            ),
                                            match.end()
                                            + 180,
                                        )
                                    ]
                                ),
                        }
                    )

    safe_composite_keys = {
        (
            row[
                "source_article"
            ],
            int(
                safe_row[
                    "char_start"
                ]
            ),
            int(
                safe_row[
                    "char_end"
                ]
            ),
        )
        for safe_row in all_safe_rows
        for row in [
            {
                "source_article":
                    normalize_article(
                        safe_row[
                            "source_article"
                        ]
                    )
            }
        ]
        if (
            normalize_article(
                safe_row[
                    "source_article"
                ]
            ),
            int(
                safe_row[
                    "char_start"
                ]
            ),
            int(
                safe_row[
                    "char_end"
                ]
            ),
        )
        in safe_row_match_counts
    }

    safe_internal_composite_rows = [
        row
        for row in composite_rows
        if not row[
            "safe_is_external"
        ]
    ]

    safe_external_composite_rows = [
        row
        for row in composite_rows
        if row[
            "safe_is_external"
        ]
    ]

    safe_internal_composite_keys = {
        (
            row[
                "source_article"
            ],
            row[
                "target_article"
            ],
            row[
                "target_paragraph"
            ],
            row[
                "subparagraph_ordinal"
            ],
            row[
                "char_start"
            ],
            row[
                "char_end"
            ],
        )
        for row in safe_internal_composite_rows
    }

    current_overlap_kind_counts = Counter(
        occurrence[
            "reference_kind"
        ]
        for row in composite_rows
        for occurrence in row[
            "current_overlapping_occurrences"
        ]
    )

    current_overlap_pattern_counts = Counter(
        occurrence[
            "detection_pattern"
        ]
        for row in composite_rows
        for occurrence in row[
            "current_overlapping_occurrences"
        ]
    )

    no_current_overlap = [
        row
        for row in composite_rows
        if not row[
            "current_overlapping_occurrences"
        ]
    ]

    multiple_current_overlap = [
        row
        for row in composite_rows
        if len(
            row[
                "current_overlapping_occurrences"
            ]
        )
        > 1
    ]

    nested_point_rows = [
        row
        for row in composite_rows
        if any(
            component[
                "subpoint"
            ]
            for component in row[
                "point_components"
            ]
        )
    ]

    deeper_point_rows = [
        row
        for row in composite_rows
        if any(
            component[
                "deeper_atoms"
            ]
            for component in row[
                "point_components"
            ]
        )
    ]

    print()
    print("=" * 120)
    print("1. BASELINE")
    print("=" * 120)

    print(
        "Stage3 Articles:",
        len(
            documents
        ),
    )

    print(
        "Occurrences:",
        total_occurrences,
    )

    print(
        "Status counts:",
        dict(
            sorted(
                status_counts.items()
            )
        ),
    )

    print(
        "I3 safe rows:",
        len(
            all_safe_rows
        ),
    )

    print(
        "I3 safe internal rows:",
        len(
            safe_internal_rows
        ),
    )

    print(
        "I3 safe external rows:",
        len(
            safe_external_rows
        ),
    )

    print()
    print("=" * 120)
    print("2. COMPOSITE INVENTORY")
    print("=" * 120)

    print(
        "Pattern counts:",
        dict(
            sorted(
                pattern_counts.items()
            )
        ),
    )

    print(
        "Composite rows tied to I3 safe mentions:",
        len(
            composite_rows
        ),
    )

    print(
        "Distinct I3 safe mentions participating in a composite:",
        len(
            safe_composite_keys
        ),
    )

    print(
        "Safe internal composite rows:",
        len(
            safe_internal_composite_rows
        ),
    )

    print(
        "Safe external composite rows:",
        len(
            safe_external_composite_rows
        ),
    )

    print(
        "Composite regex matches not tied to I3 safe rows:",
        len(
            unmatched_composites
        ),
    )

    print(
        "Composite rows with nested point/subpoint syntax:",
        len(
            nested_point_rows
        ),
    )

    print(
        "Composite rows with >2 point atoms:",
        len(
            deeper_point_rows
        ),
    )

    print()
    print("=" * 120)
    print("3. CURRENT PRODUCTION INSIDE COMPOSITE SPANS")
    print("=" * 120)

    print(
        "Current overlap reference-kind counts:",
        dict(
            sorted(
                current_overlap_kind_counts.items()
            )
        ),
    )

    print(
        "Current overlap detection-pattern counts:",
        dict(
            sorted(
                current_overlap_pattern_counts.items()
            )
        ),
    )

    print(
        "Composite rows with no current occurrence overlap:",
        len(
            no_current_overlap
        ),
    )

    print(
        "Composite rows with >1 current occurrence overlap:",
        len(
            multiple_current_overlap
        ),
    )

    print()
    print("=" * 120)
    print("4. REPRESENTATIVE COMPOSITE SAMPLES")
    print("=" * 120)

    for row in composite_rows[
        :35
    ]:
        print(
            {
                "source_article":
                    row[
                        "source_article"
                    ],

                "pattern":
                    row[
                        "pattern"
                    ],

                "safe_classification":
                    row[
                        "safe_classification"
                    ],

                "safe_is_external":
                    row[
                        "safe_is_external"
                    ],

                "target_article":
                    row[
                        "target_article"
                    ],

                "target_paragraph":
                    row[
                        "target_paragraph"
                    ],

                "subparagraph":
                    row[
                        "subparagraph_number"
                    ]
                    or row[
                        "subparagraph_ordinal"
                    ],

                "points":
                    row[
                        "point_components"
                    ],

                "current_overlaps":
                    row[
                        "current_overlapping_occurrences"
                    ],

                "context":
                    row[
                        "context"
                    ],
            }
        )

    print()
    print("=" * 120)
    print("5. UNMATCHED COMPOSITE SAMPLES")
    print("=" * 120)

    for row in unmatched_composites[
        :25
    ]:
        print(
            row
        )

    checks = {
        "stage3_articles_737":
            len(
                documents
            )
            == 737,

        "occurrences_4857":
            total_occurrences
            == 4857,

        "status_distribution_exact":
            status_counts
            == Counter(
                {
                    legal_addresses.EXTERNAL_ACT:
                        476,
                    legal_addresses.RESOLVED:
                        4368,
                    legal_addresses.UNRESOLVED:
                        13,
                }
            ),

        "i3_safe_rows_179":
            len(
                all_safe_rows
            )
            == 179,

        "i3_safe_internal_175":
            len(
                safe_internal_rows
            )
            == 175,

        "i3_safe_external_4":
            len(
                safe_external_rows
            )
            == 4,

        "composite_inventory_nonempty":
            bool(
                composite_rows
            ),

        "composite_safe_key_accounting_consistent":
            len(
                safe_composite_keys
            )
            <= len(
                all_safe_rows
            ),
    }

    print()
    print("=" * 120)
    print("6. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    summary = {
        "stage3_articles":
            len(
                documents
            ),

        "occurrences":
            total_occurrences,

        "status_counts":
            dict(
                sorted(
                    status_counts.items()
                )
            ),

        "i3_safe_rows":
            len(
                all_safe_rows
            ),

        "i3_safe_internal_rows":
            len(
                safe_internal_rows
            ),

        "i3_safe_external_rows":
            len(
                safe_external_rows
            ),

        "pattern_counts":
            dict(
                sorted(
                    pattern_counts.items()
                )
            ),

        "composite_rows":
            len(
                composite_rows
            ),

        "distinct_safe_composite_mentions":
            len(
                safe_composite_keys
            ),

        "safe_internal_composite_rows":
            len(
                safe_internal_composite_rows
            ),

        "safe_external_composite_rows":
            len(
                safe_external_composite_rows
            ),

        "current_overlap_kind_counts":
            dict(
                sorted(
                    current_overlap_kind_counts.items()
                )
            ),

        "current_overlap_pattern_counts":
            dict(
                sorted(
                    current_overlap_pattern_counts.items()
                )
            ),

        "no_current_overlap_rows":
            len(
                no_current_overlap
            ),

        "multiple_current_overlap_rows":
            len(
                multiple_current_overlap
            ),

        "nested_point_rows":
            len(
                nested_point_rows
            ),

        "deeper_point_rows":
            len(
                deeper_point_rows
            ),

        "unmatched_composites":
            unmatched_composites,

        "rows":
            composite_rows,

        "checks":
            checks,

        "overall_green":
            overall,

        "production_code_modified":
            False,

        "network_used":
            False,
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("7. RESULT")
    print("=" * 120)

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Overall diagnostic:",
        "GREEN"
        if overall
        else "RED",
    )

    print(
        "Production code modified: False"
    )

    print(
        "Network used: False"
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
