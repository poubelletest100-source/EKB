from __future__ import annotations

from collections import Counter
import importlib.util
import json
from pathlib import Path
import re
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as current_legal_addresses
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

BASELINE_MODULE = (
    ROOT
    / "checkpoints"
    / "p1_03i8_red_pre_i9_20260815"
    / "modules"
    / "legal_addresses.py"
)

I7_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03i7"
    / "point_subparagraph_composition_inventory.json"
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


def load_baseline_module():
    spec = importlib.util.spec_from_file_location(
        "p1_03h_baseline_legal_addresses",
        BASELINE_MODULE,
    )

    if (
        spec is None
        or spec.loader is None
    ):
        raise RuntimeError(
            f"Unable to create import spec for {BASELINE_MODULE}"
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


def main() -> int:
    print("=" * 120)
    print("P1-03I9B - STRICT TRANSITION NON-REGRESSION VS PRE-I9 CHECKPOINT")
    print("=" * 120)

    if not BASELINE_MODULE.exists():
        print(
            "ERROR: pre-I9 checkpoint module missing:",
            BASELINE_MODULE,
        )
        return 2

    if not I7_JSON.exists():
        print(
            "ERROR: I7 summary missing:",
            I7_JSON,
        )
        return 2

    baseline = load_baseline_module()

    i7 = json.loads(
        I7_JSON.read_text(
            encoding="utf-8"
        )
    )

    internal_composites = [
        row
        for row in i7[
            "rows"
        ]
        if not row[
            "safe_is_external"
        ]
    ]

    composite_spans_by_article = {}

    for row in internal_composites:
        composite_spans_by_article.setdefault(
            normalize_article(
                row[
                    "source_article"
                ]
            ),
            [],
        ).append(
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

    documents = parse_documents()

    baseline_total = 0
    current_total = 0

    baseline_status = Counter()
    current_status = Counter()

    baseline_removed_total = 0
    current_new_total = 0

    current_new_patterns = Counter()

    article_differences = []

    baseline_removed_failures = []

    for article, document in documents.items():
        text = str(
            document.get(
                "text",
                "",
            )
        )

        scopes = document.get(
            "legal_scopes",
            [],
        )

        before = (
            baseline.extract_internal_reference_occurrences(
                text,
                source_celex="32013R0575",
                source_article=article,
                legal_scopes=scopes,
            )
        )

        after = (
            current_legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex="32013R0575",
                source_article=article,
                legal_scopes=scopes,
            )
        )

        baseline_total += len(
            before
        )

        current_total += len(
            after
        )

        baseline_status.update(
            occurrence.resolution_status
            for occurrence in before
        )

        current_status.update(
            occurrence.resolution_status
            for occurrence in after
        )

        spans = composite_spans_by_article.get(
            article,
            [],
        )

        removed_indexes = set()

        for span_start, span_end in spans:
            matches = [
                index
                for index, occurrence in enumerate(
                    before
                )
                if (
                    occurrence.resolution_status
                    == baseline.RESOLVED
                    and occurrence.reference_kind
                    == "POINT"
                    and occurrence.detection_pattern
                    == "point_relative"
                    and overlaps(
                        occurrence.char_start,
                        occurrence.char_end,
                        span_start,
                        span_end,
                    )
                )
            ]

            if len(matches) != 1:
                baseline_removed_failures.append(
                    {
                        "source_article":
                            article,
                        "span":
                            (
                                span_start,
                                span_end,
                            ),
                        "match_count":
                            len(
                                matches
                            ),
                        "matches":
                            [
                                before[
                                    index
                                ].as_dict()
                                for index in matches
                            ],
                    }
                )
                continue

            removed_indexes.add(
                matches[
                    0
                ]
            )

        before_retained = [
            occurrence.as_dict()
            for index, occurrence in enumerate(
                before
            )
            if index not in removed_indexes
        ]

        after_new = [
            occurrence
            for occurrence in after
            if occurrence.detection_pattern
            in {
                "subparagraph_internal",
                "point_subparagraph",
            }
        ]

        after_retained = [
            occurrence.as_dict()
            for occurrence in after
            if occurrence.detection_pattern
            not in {
                "subparagraph_internal",
                "point_subparagraph",
            }
        ]

        baseline_removed_total += len(
            removed_indexes
        )

        current_new_total += len(
            after_new
        )

        current_new_patterns.update(
            occurrence.detection_pattern
            for occurrence in after_new
        )

        if before_retained != after_retained:
            first_difference = None

            for index in range(
                min(
                    len(
                        before_retained
                    ),
                    len(
                        after_retained
                    ),
                )
            ):
                if (
                    before_retained[
                        index
                    ]
                    != after_retained[
                        index
                    ]
                ):
                    first_difference = {
                        "index":
                            index,
                        "baseline":
                            before_retained[
                                index
                            ],
                        "current":
                            after_retained[
                                index
                            ],
                    }
                    break

            if (
                first_difference is None
                and len(
                    before_retained
                )
                != len(
                    after_retained
                )
            ):
                first_difference = {
                    "index":
                        min(
                            len(
                                before_retained
                            ),
                            len(
                                after_retained
                            ),
                        ),
                    "baseline_length":
                        len(
                            before_retained
                        ),
                    "current_length":
                        len(
                            after_retained
                        ),
                }

            article_differences.append(
                {
                    "source_article":
                        article,
                    "baseline_retained":
                        len(
                            before_retained
                        ),
                    "current_retained":
                        len(
                            after_retained
                        ),
                    "first_difference":
                        first_difference,
                }
            )

    expected_baseline_status = Counter(
        {
            baseline.EXTERNAL_ACT: 476,
            baseline.RESOLVED: 4368,
            baseline.UNRESOLVED: 13,
        }
    )

    expected_current_status = Counter(
        {
            current_legal_addresses.EXTERNAL_ACT: 476,
            current_legal_addresses.RESOLVED: 4506,
            current_legal_addresses.UNRESOLVED: 13,
        }
    )

    checks = {
        "stage3_articles_737":
            len(
                documents
            )
            == 737,

        "baseline_total_4857":
            baseline_total
            == 4857,

        "baseline_status_exact":
            baseline_status
            == expected_baseline_status,

        "current_total_4995":
            current_total
            == 4995,

        "current_status_exact":
            current_status
            == expected_current_status,

        "baseline_removed_exactly_37":
            baseline_removed_total
            == 37
            and not baseline_removed_failures,

        "current_new_exactly_175":
            current_new_total
            == 175,

        "new_pattern_distribution_exact":
            current_new_patterns
            == Counter(
                {
                    "subparagraph_internal":
                        138,
                    "point_subparagraph":
                        37,
                }
            ),

        "retained_4820_occurrences_exactly_preserved":
            not article_differences
            and (
                baseline_total
                - baseline_removed_total
            )
            == 4820
            and (
                current_total
                - current_new_total
            )
            == 4820,
    }

    print()
    print("=" * 120)
    print("1. GLOBAL TRANSITION")
    print("=" * 120)

    print(
        "Baseline occurrences:",
        baseline_total,
    )

    print(
        "Current occurrences:",
        current_total,
    )

    print(
        "Baseline removed point_relative:",
        baseline_removed_total,
    )

    print(
        "Current new I9 occurrences:",
        current_new_total,
    )

    print(
        "New pattern distribution:",
        dict(
            sorted(
                current_new_patterns.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. STRICT RETAINED BASELINE")
    print("=" * 120)

    print(
        "Expected retained baseline:",
        baseline_total
        - baseline_removed_total,
    )

    print(
        "Current retained non-I9:",
        current_total
        - current_new_total,
    )

    print(
        "Articles with retained occurrence differences:",
        len(
            article_differences
        ),
    )

    print(
        "Baseline removal failures:",
        len(
            baseline_removed_failures
        ),
    )

    if article_differences:
        print()
        print(
            "Difference samples:"
        )

        for row in article_differences[
            :10
        ]:
            print(
                row
            )

    if baseline_removed_failures:
        print()
        print(
            "Removal failure samples:"
        )

        for row in baseline_removed_failures[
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
