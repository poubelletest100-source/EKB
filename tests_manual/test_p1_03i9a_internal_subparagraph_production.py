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


EXPECTED_TOTAL = 4995

EXPECTED_STATUS = Counter(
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


def normalize_point(value: str) -> str:
    text = str(value or "").strip()

    if not text:
        return ""

    if text.isdigit():
        return str(int(text))

    return text.casefold()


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
        normalize_point(
            str(
                getattr(
                    target,
                    "point",
                    "",
                )
                or ""
            )
        ),
        normalize_point(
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
        normalize_point(point),
        normalize_point(subpoint),
    )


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


def main() -> int:
    print("=" * 120)
    print("P1-03I9A - INTERNAL SUBPARAGRAPH PRODUCTION CONTRACT")
    print("=" * 120)

    for required in (
        I6_JSON,
        I7_JSON,
    ):
        if not required.exists():
            print(
                "ERROR: required diagnostic missing:",
                required,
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

    external_rows = [
        row
        for row in i6.get(
            "evaluated_rows",
            [],
        )
        if row.get(
            "external_target_celex"
        )
    ]

    # I6 evaluated_rows intentionally contains internal rows only.  External
    # safe rows are recovered from I7, where two are composites and all four
    # safe external mentions remain represented in the original I3 metadata.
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

    external_composite_rows = [
        row
        for row in i7[
            "rows"
        ]
        if row[
            "safe_is_external"
        ]
    ]

    composite_by_safe_key = {}

    for row in internal_rows:
        key = (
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

        matches = [
            candidate
            for candidate in composite_rows
            if (
                normalize_article(
                    candidate[
                        "source_article"
                    ]
                )
                == key[
                    0
                ]
                and int(
                    candidate[
                        "char_start"
                    ]
                )
                <= key[
                    1
                ]
                and key[
                    2
                ]
                <= int(
                    candidate[
                        "char_end"
                    ]
                )
            )
        ]

        if len(matches) == 1:
            composite_by_safe_key[
                key
            ] = matches[
                0
            ]

    specs = []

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

        key = (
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
            key
        )

        if composite is None:
            specs.append(
                {
                    "source_article":
                        source_article,
                    "family":
                        "STANDALONE",
                    "anchor_start":
                        lexeme_start,
                    "anchor_end":
                        lexeme_end,
                    "kind":
                        "SUBPARAGRAPH",
                    "pattern":
                        "subparagraph_internal",
                    "targets":
                        [
                            expected_target_tuple(
                                article=target_article,
                                paragraph=target_paragraph,
                                subparagraph=subparagraph,
                            )
                        ],
                }
            )
            continue

        specs.append(
            {
                "source_article":
                    source_article,
                "family":
                    "COMPOSITE_POINT",
                "anchor_start":
                    int(
                        composite[
                            "char_start"
                        ]
                    ),
                "anchor_end":
                    int(
                        composite[
                            "char_end"
                        ]
                    ),
                "kind":
                    "POINT",
                "pattern":
                    "point_subparagraph",
                "targets":
                    [
                        expected_target_tuple(
                            article=target_article,
                            paragraph=target_paragraph,
                            subparagraph=subparagraph,
                            point=component[
                                "point"
                            ],
                            subpoint=component[
                                "subpoint"
                            ],
                        )
                        for component in composite[
                            "point_components"
                        ]
                    ],
            }
        )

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

    new_occurrences = [
        occurrence
        for occurrence in all_occurrences
        if occurrence.detection_pattern
        in {
            "subparagraph_internal",
            "point_subparagraph",
        }
    ]

    new_pattern_counts = Counter(
        occurrence.detection_pattern
        for occurrence in new_occurrences
    )

    exact_matches = []
    missing_specs = []
    duplicate_specs = []

    for spec in specs:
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
                    "kind"
                ]
                and occurrence.detection_pattern
                == spec[
                    "pattern"
                ]
                and [
                    target_tuple(
                        target
                    )
                    for target in occurrence.targets
                ]
                == spec[
                    "targets"
                ]
            )
        ]

        if len(candidates) == 1:
            exact_matches.append(
                candidates[
                    0
                ]
            )
        elif not candidates:
            missing_specs.append(
                spec
            )
        else:
            duplicate_specs.append(
                {
                    "spec":
                        spec,
                    "count":
                        len(
                            candidates
                        ),
                }
            )

    composite_overlap_failures = []

    for spec in specs:
        if spec[
            "family"
        ] != "COMPOSITE_POINT":
            continue

        overlapping = [
            occurrence
            for occurrence in occurrences_by_article[
                spec[
                    "source_article"
                ]
            ]
            if overlaps(
                occurrence.char_start,
                occurrence.char_end,
                spec[
                    "anchor_start"
                ],
                spec[
                    "anchor_end"
                ],
            )
        ]

        new = [
            occurrence
            for occurrence in overlapping
            if occurrence.detection_pattern
            == "point_subparagraph"
        ]

        old_generic = [
            occurrence
            for occurrence in overlapping
            if occurrence.detection_pattern
            == "point_relative"
        ]

        if (
            len(
                new
            )
            != 1
            or old_generic
        ):
            composite_overlap_failures.append(
                {
                    "spec":
                        spec,
                    "overlapping":
                        [
                            occurrence.as_dict()
                            for occurrence in overlapping
                        ],
                }
            )

    # The four proven external-safe rows are intentionally deferred.  The two
    # external composite spans from I7 must not accidentally receive I9
    # internal patterns.
    external_capture_failures = []

    for row in external_composite_rows:
        article = normalize_article(
            row[
                "source_article"
            ]
        )

        for occurrence in occurrences_by_article[
            article
        ]:
            if (
                occurrence.detection_pattern
                in {
                    "subparagraph_internal",
                    "point_subparagraph",
                }
                and overlaps(
                    occurrence.char_start,
                    occurrence.char_end,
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
            ):
                external_capture_failures.append(
                    {
                        "row":
                            row,
                        "occurrence":
                            occurrence.as_dict(),
                    }
                )

    # Fail-closed relative form without source identity.
    synthetic = (
        legal_addresses.extract_internal_reference_occurrences(
            "The requirement in the first subparagraph of this paragraph applies.",
            source_celex="32013R0575",
            source_article="",
        )
    )

    no_source_resolved = [
        occurrence
        for occurrence in synthetic
        if (
            occurrence.detection_pattern
            == "subparagraph_internal"
            and occurrence.resolution_status
            == legal_addresses.RESOLVED
        )
    ]

    checks = {
        "stage3_articles_737":
            len(
                documents
            )
            == 737,

        "occurrences_4995":
            len(
                all_occurrences
            )
            == EXPECTED_TOTAL,

        "status_distribution_exact":
            status_counts
            == EXPECTED_STATUS,

        "contract_specs_175":
            len(
                specs
            )
            == 175,

        "standalone_specs_138":
            sum(
                spec[
                    "family"
                ]
                == "STANDALONE"
                for spec in specs
            )
            == 138,

        "composite_specs_37":
            sum(
                spec[
                    "family"
                ]
                == "COMPOSITE_POINT"
                for spec in specs
            )
            == 37,

        "new_occurrences_exactly_175":
            len(
                new_occurrences
            )
            == 175,

        "new_pattern_distribution_exact":
            new_pattern_counts
            == Counter(
                {
                    "subparagraph_internal":
                        138,
                    "point_subparagraph":
                        37,
                }
            ),

        "all_175_contract_specs_exact":
            len(
                exact_matches
            )
            == 175
            and not missing_specs
            and not duplicate_specs,

        "composite_replaces_point_relative_exactly":
            not composite_overlap_failures,

        "external_safe_rows_4_deferred":
            external_safe_count
            == 4,

        "no_external_safe_composite_capture":
            not external_capture_failures,

        "no_source_fail_closed":
            not no_source_resolved,
    }

    print()
    print("=" * 120)
    print("1. GLOBAL")
    print("=" * 120)

    print(
        "Stage3 Articles:",
        len(
            documents
        ),
    )

    print(
        "Occurrences:",
        len(
            all_occurrences
        ),
    )

    print(
        "Status counts:",
        dict(
            sorted(
                status_counts.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. I9 INTERNAL CONTRACT")
    print("=" * 120)

    print(
        "Expected specs:",
        len(
            specs
        ),
    )

    print(
        "Exact matches:",
        len(
            exact_matches
        ),
    )

    print(
        "Missing specs:",
        len(
            missing_specs
        ),
    )

    print(
        "Duplicate specs:",
        len(
            duplicate_specs
        ),
    )

    print(
        "New occurrence patterns:",
        dict(
            sorted(
                new_pattern_counts.items()
            )
        ),
    )

    print(
        "Composite overlap failures:",
        len(
            composite_overlap_failures
        ),
    )

    print(
        "External-safe composite captures:",
        len(
            external_capture_failures
        ),
    )

    print(
        "No-source RESOLVED failures:",
        len(
            no_source_resolved
        ),
    )

    if missing_specs:
        print()
        print(
            "Missing samples:"
        )

        for row in missing_specs[
            :20
        ]:
            print(
                row
            )

    if composite_overlap_failures:
        print()
        print(
            "Composite overlap failure samples:"
        )

        for row in composite_overlap_failures[
            :10
        ]:
            print(
                row
            )

    print()
    print("=" * 120)
    print("3. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    print()
    print("=" * 120)
    print("4. RESULT")
    print("=" * 120)

    print(
        "Overall:",
        "GREEN"
        if overall
        else "RED",
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
