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

I6_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03i6"
    / "logical_subparagraph_segmentation.json"
)

I7_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03i7"
    / "point_subparagraph_composition_inventory.json"
)


EXPECTED_PRE_TOTAL = 4857
EXPECTED_POST_TOTAL = 4995

EXPECTED_PRE_STATUS = Counter(
    {
        legal_addresses.EXTERNAL_ACT: 476,
        legal_addresses.RESOLVED: 4368,
        legal_addresses.UNRESOLVED: 13,
    }
)

EXPECTED_POST_STATUS = Counter(
    {
        legal_addresses.EXTERNAL_ACT: 476,
        legal_addresses.RESOLVED: 4506,
        legal_addresses.UNRESOLVED: 13,
    }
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


def normalize_point_atom(value: str) -> str:
    text = str(value or "").strip()

    if not text:
        return ""

    if text.isdigit():
        return str(int(text))

    return text.casefold()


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


def target_tuple(target) -> tuple:
    return (
        str(
            getattr(
                target,
                "article",
                "",
            )
            or ""
        ).upper(),
        str(
            getattr(
                target,
                "paragraph",
                "",
            )
            or ""
        ).upper(),
        str(
            getattr(
                target,
                "subparagraph",
                "",
            )
            or ""
        ).upper(),
        normalize_point_atom(
            str(
                getattr(
                    target,
                    "point",
                    "",
                )
                or ""
            )
        ),
        normalize_point_atom(
            str(
                getattr(
                    target,
                    "subpoint",
                    "",
                )
                or ""
            )
        ),
    )


def expected_target_tuple(
    *,
    article: str,
    paragraph: str,
    subparagraph: int,
    point: str = "",
    subpoint: str = "",
) -> tuple:
    return (
        str(article or "").upper(),
        str(paragraph or "").upper(),
        str(subparagraph),
        normalize_point_atom(point),
        normalize_point_atom(subpoint),
    )


def occurrence_dict(occurrence) -> dict:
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
                target_tuple(
                    target
                )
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
    print("P1-03I8 - INTERNAL SUBPARAGRAPH PRODUCTION CONTRACT - RED")
    print("=" * 120)

    missing = [
        path
        for path in (
            I6_JSON,
            I7_JSON,
        )
        if not path.exists()
    ]

    if missing:
        for path in missing:
            print(
                "ERROR: required diagnostic missing:",
                path,
            )
        return 2

    i6 = json.loads(
        I6_JSON.read_text(
            encoding="utf-8"
        )
    )

    i7 = json.loads(
        I7_JSON.read_text(
            encoding="utf-8"
        )
    )

    internal_rows = i6[
        "evaluated_rows"
    ]

    external_safe_count = int(
        i6[
            "safe_external_rows"
        ]
    )

    composite_rows = [
        row
        for row in i7[
            "rows"
        ]
        if not row[
            "safe_is_external"
        ]
    ]

    documents = parse_documents()

    occurrences_by_article = {}
    all_occurrences = []
    status_counts = Counter()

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

        all_occurrences.extend(
            occurrences
        )

        status_counts.update(
            occurrence.resolution_status
            for occurrence in occurrences
        )

    composite_by_safe_key = {}
    composite_precondition_failures = []

    for safe_row in internal_rows:
        source_article = normalize_article(
            safe_row[
                "source_article"
            ]
        )

        lexeme_start = int(
            safe_row[
                "char_start"
            ]
        )

        lexeme_end = int(
            safe_row[
                "char_end"
            ]
        )

        matches = [
            row
            for row in composite_rows
            if (
                normalize_article(
                    row[
                        "source_article"
                    ]
                )
                == source_article
                and int(
                    row[
                        "char_start"
                    ]
                )
                <= lexeme_start
                and lexeme_end
                <= int(
                    row[
                        "char_end"
                    ]
                )
            )
        ]

        if len(matches) > 1:
            composite_precondition_failures.append(
                {
                    "source_article":
                        source_article,
                    "char_start":
                        lexeme_start,
                    "char_end":
                        lexeme_end,
                    "reason":
                        "MULTIPLE_COMPOSITE_MATCHES",
                    "matches":
                        matches,
                }
            )

        if len(matches) == 1:
            composite_by_safe_key[
                (
                    source_article,
                    lexeme_start,
                    lexeme_end,
                )
            ] = matches[
                0
            ]

    standalone_rows = [
        row
        for row in internal_rows
        if (
            normalize_article(
                row[
                    "source_article"
                ]
            ),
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
        not in composite_by_safe_key
    ]

    internal_composite_rows = [
        row
        for row in internal_rows
        if (
            normalize_article(
                row[
                    "source_article"
                ]
            ),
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
        in composite_by_safe_key
    ]

    expected_specs = []

    baseline_composite_point_occurrences = []

    for row in internal_rows:
        source_article = normalize_article(
            row[
                "source_article"
            ]
        )

        lexeme_start = int(
            row[
                "char_start"
            ]
        )

        lexeme_end = int(
            row[
                "char_end"
            ]
        )

        safe_key = (
            source_article,
            lexeme_start,
            lexeme_end,
        )

        target_article = normalize_article(
            row[
                "target_article"
            ]
        )

        target_paragraph = str(
            row[
                "target_paragraph"
            ]
            or ""
        ).upper()

        subparagraph = int(
            row[
                "requested_ordinal_number"
            ]
        )

        composite = composite_by_safe_key.get(
            safe_key
        )

        if composite is None:
            expected_specs.append(
                {
                    "source_article":
                        source_article,

                    "family":
                        "STANDALONE",

                    "anchor_start":
                        lexeme_start,

                    "anchor_end":
                        lexeme_end,

                    "expected_kind":
                        "SUBPARAGRAPH",

                    "expected_pattern":
                        "subparagraph_internal",

                    "expected_targets":
                        [
                            expected_target_tuple(
                                article=
                                    target_article,
                                paragraph=
                                    target_paragraph,
                                subparagraph=
                                    subparagraph,
                            )
                        ],
                }
            )
            continue

        composite_start = int(
            composite[
                "char_start"
            ]
        )

        composite_end = int(
            composite[
                "char_end"
            ]
        )

        expected_targets = []

        for point_component in composite[
            "point_components"
        ]:
            expected_targets.append(
                expected_target_tuple(
                    article=
                        target_article,
                    paragraph=
                        target_paragraph,
                    subparagraph=
                        subparagraph,
                    point=
                        point_component[
                            "point"
                        ],
                    subpoint=
                        point_component[
                            "subpoint"
                        ],
                )
            )

        expected_specs.append(
            {
                "source_article":
                    source_article,

                "family":
                    "COMPOSITE_POINT",

                "anchor_start":
                    composite_start,

                "anchor_end":
                    composite_end,

                "expected_kind":
                    "POINT",

                "expected_pattern":
                    "point_subparagraph",

                "expected_targets":
                    expected_targets,
            }
        )

        overlapping = [
            occurrence
            for occurrence in occurrences_by_article[
                source_article
            ]
            if overlaps(
                occurrence.char_start,
                occurrence.char_end,
                composite_start,
                composite_end,
            )
        ]

        if (
            len(
                overlapping
            )
            != 1
            or overlapping[
                0
            ].resolution_status
            != legal_addresses.RESOLVED
            or overlapping[
                0
            ].reference_kind
            != "POINT"
            or overlapping[
                0
            ].detection_pattern
            != "point_relative"
        ):
            composite_precondition_failures.append(
                {
                    "source_article":
                        source_article,

                    "char_start":
                        composite_start,

                    "char_end":
                        composite_end,

                    "reason":
                        "CURRENT_COMPOSITE_OVERLAP_NOT_EXACT_POINT_RELATIVE",

                    "overlapping":
                        [
                            occurrence_dict(
                                occurrence
                            )
                            for occurrence in overlapping
                        ],
                }
            )
        else:
            baseline_composite_point_occurrences.append(
                overlapping[
                    0
                ]
            )

    # Current product capability: expected to be missing.
    current_contract_matches = []
    current_contract_missing = []

    for spec in expected_specs:
        candidates = [
            occurrence
            for occurrence in occurrences_by_article[
                spec[
                    "source_article"
                ]
            ]
            if (
                occurrence.char_start
                <= spec[
                    "anchor_start"
                ]
                and spec[
                    "anchor_end"
                ]
                <= occurrence.char_end
                and occurrence.resolution_status
                == legal_addresses.RESOLVED
                and occurrence.reference_kind
                == spec[
                    "expected_kind"
                ]
                and occurrence.detection_pattern
                == spec[
                    "expected_pattern"
                ]
                and [
                    target_tuple(
                        target
                    )
                    for target in occurrence.targets
                ]
                == spec[
                    "expected_targets"
                ]
            )
        ]

        if candidates:
            current_contract_matches.append(
                {
                    "spec":
                        spec,

                    "occurrences":
                        [
                            occurrence_dict(
                                candidate
                            )
                            for candidate in candidates
                        ],
                }
            )
        else:
            current_contract_missing.append(
                spec
            )

    preconditions = {
        "stage3_articles_737":
            len(
                documents
            )
            == 737,

        "baseline_total_4857":
            len(
                all_occurrences
            )
            == EXPECTED_PRE_TOTAL,

        "baseline_status_distribution_exact":
            status_counts
            == EXPECTED_PRE_STATUS,

        "i6_internal_rows_175":
            len(
                internal_rows
            )
            == 175,

        "i6_external_rows_4_deferred":
            external_safe_count
            == 4,

        "internal_partition_138_standalone_37_composite":
            (
                len(
                    standalone_rows
                )
                == 138
                and len(
                    internal_composite_rows
                )
                == 37
            ),

        "composite_preconditions_exact":
            not composite_precondition_failures,

        "baseline_composite_point_occurrences_37":
            len(
                baseline_composite_point_occurrences
            )
            == 37,

        "expected_spec_count_175":
            len(
                expected_specs
            )
            == 175,
    }

    target_checks = {
        "all_175_internal_contract_occurrences_present":
            len(
                current_contract_matches
            )
            == 175,

        "no_internal_contract_occurrence_missing":
            not current_contract_missing,

        "post_total_4995":
            len(
                all_occurrences
            )
            == EXPECTED_POST_TOTAL,

        "post_status_distribution_exact":
            status_counts
            == EXPECTED_POST_STATUS,
    }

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
        "Current occurrences:",
        len(
            all_occurrences
        ),
    )

    print(
        "Current status counts:",
        dict(
            sorted(
                status_counts.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. INTERNAL SAFE CONTRACT PARTITION")
    print("=" * 120)

    print(
        "Internal safe rows:",
        len(
            internal_rows
        ),
    )

    print(
        "Standalone internal rows:",
        len(
            standalone_rows
        ),
    )

    print(
        "Composite internal rows:",
        len(
            internal_composite_rows
        ),
    )

    print(
        "External safe rows deferred:",
        external_safe_count,
    )

    print(
        "Baseline point_relative occurrences replaced by composites:",
        len(
            baseline_composite_point_occurrences
        ),
    )

    print(
        "Composite precondition failures:",
        len(
            composite_precondition_failures
        ),
    )

    print()
    print("=" * 120)
    print("3. EXPECTED POST-PATCH TRANSITION")
    print("=" * 120)

    print(
        "Current baseline:",
        EXPECTED_PRE_TOTAL,
    )

    print(
        "Remove/replace current point_relative:",
        -37,
    )

    print(
        "Add 175 internal subparagraph-aware occurrences:",
        175,
    )

    print(
        "Expected post total:",
        EXPECTED_POST_TOTAL,
    )

    print(
        "Expected post status:",
        dict(
            sorted(
                EXPECTED_POST_STATUS.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("4. CURRENT PRODUCT GAP")
    print("=" * 120)

    print(
        "Contract occurrences already present:",
        len(
            current_contract_matches
        ),
    )

    print(
        "Contract occurrences missing:",
        len(
            current_contract_missing
        ),
    )

    print(
        "Standalone expected:",
        len(
            standalone_rows
        ),
    )

    print(
        "Composite expected:",
        len(
            internal_composite_rows
        ),
    )

    print()
    print(
        "Sample missing contract specs:"
    )

    for spec in current_contract_missing[
        :20
    ]:
        print(
            spec
        )

    print()
    print("=" * 120)
    print("5. PRECONDITIONS")
    print("=" * 120)

    for name, passed in preconditions.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    preconditions_green = all(
        preconditions.values()
    )

    print()
    print("=" * 120)
    print("6. TARGET CONTRACT - EXPECTED RED BEFORE PATCH")
    print("=" * 120)

    for name, passed in target_checks.items():
        print(
            f"{name} => {'PASS' if passed else 'RED_EXPECTED'}"
        )

    target_green = all(
        target_checks.values()
    )

    print()
    print("=" * 120)
    print("7. RESULT")
    print("=" * 120)

    if not preconditions_green:
        print(
            "STATUS: INVALID RED HARNESS / PRECONDITION FAILURE"
        )
        return 1

    if target_green:
        print(
            "STATUS: UNEXPECTEDLY GREEN - PRODUCT ALREADY SATISFIES CONTRACT"
        )
        return 0

    print(
        "STATUS: RED AS EXPECTED"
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

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
