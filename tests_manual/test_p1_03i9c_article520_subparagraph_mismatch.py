from __future__ import annotations

from collections import Counter
import importlib.util
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses


I9A_SCRIPT = (
    ROOT
    / "tests_manual"
    / "test_p1_03i9a_internal_subparagraph_production.py"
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


def load_i9a_module():
    spec = importlib.util.spec_from_file_location(
        "p1_03i9a_contract_module",
        I9A_SCRIPT,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to import {I9A_SCRIPT}"
        )

    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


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


def build_specs(i6: dict, i7: dict) -> list[dict]:
    internal_rows = i6[
        "evaluated_rows"
    ]

    composite_rows = [
        row
        for row in i7[
            "rows"
        ]
        if not row[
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

    return specs


def occurrence_view(occurrence) -> dict:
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
            )
            or "",
        "external_target_celex":
            getattr(
                occurrence,
                "external_target_celex",
                "",
            )
            or "",
    }


def occurrence_matches_spec(
    occurrence,
    spec: dict,
) -> bool:
    return (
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


def context(
    text: str,
    start: int,
    end: int,
    radius: int = 180,
) -> str:
    left = max(
        0,
        start - radius,
    )
    right = min(
        len(text),
        end + radius,
    )

    return text[
        left:right
    ].replace(
        "\r",
        "\\r",
    ).replace(
        "\n",
        "\\n",
    )


def paragraph_marker_view(
    match,
    text: str,
) -> dict:
    start = match.start()
    end = match.end()

    return {
        "label":
            match.group(
                "label"
            ),
        "span":
            (
                start,
                end,
            ),
        "text":
            text[
                max(
                    0,
                    start - 35,
                ):
                min(
                    len(text),
                    end + 70,
                )
            ].replace(
                "\r",
                "\\r",
            ).replace(
                "\n",
                "\\n",
            ),
    }


def main() -> int:
    print(
        "=" * 120
    )
    print(
        "P1-03I9C - ARTICLE 520 SUBPARAGRAPH MISMATCH DIAGNOSTIC"
    )
    print(
        "=" * 120
    )

    for required in (
        I9A_SCRIPT,
        I6_JSON,
        I7_JSON,
    ):
        if not required.exists():
            print(
                "ERROR: required diagnostic missing:",
                required,
            )
            return 2

    i9a = load_i9a_module()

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

    specs = build_specs(
        i6,
        i7,
    )

    documents = (
        i9a.parse_documents()
    )

    occurrences_by_article = {}
    indexed_new_occurrences = []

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

        for index, occurrence in enumerate(
            occurrences
        ):
            if occurrence.detection_pattern in {
                "subparagraph_internal",
                "point_subparagraph",
            }:
                indexed_new_occurrences.append(
                    (
                        article,
                        index,
                        occurrence,
                    )
                )

    matched_occurrence_keys = set()
    exact_specs = []
    missing_specs = []
    duplicate_specs = []

    for spec in specs:
        candidates = [
            (
                index,
                occurrence,
            )
            for index, occurrence in enumerate(
                occurrences_by_article[
                    spec[
                        "source_article"
                    ]
                ]
            )
            if occurrence_matches_spec(
                occurrence,
                spec,
            )
        ]

        if len(candidates) == 1:
            index, occurrence = candidates[
                0
            ]
            exact_specs.append(
                spec
            )
            matched_occurrence_keys.add(
                (
                    spec[
                        "source_article"
                    ],
                    index,
                )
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

    unexpected = [
        (
            article,
            index,
            occurrence,
        )
        for (
            article,
            index,
            occurrence,
        ) in indexed_new_occurrences
        if (
            article,
            index,
        )
        not in matched_occurrence_keys
    ]

    missing_520 = [
        spec
        for spec in missing_specs
        if spec[
            "source_article"
        ]
        == "520"
    ]

    unexpected_520 = [
        (
            article,
            index,
            occurrence,
        )
        for (
            article,
            index,
            occurrence,
        ) in unexpected
        if article == "520"
    ]

    article_520 = str(
        documents[
            "520"
        ].get(
            "text",
            "",
        )
    )

    raw_candidates_520 = [
        candidate.occurrence
        for candidate in (
            legal_addresses._subparagraph_candidates(
                article_520,
                source_celex="32013R0575",
                source_article="520",
            )
        )
    ]

    print()
    print(
        "=" * 120
    )
    print(
        "1. GLOBAL EXPECTED VS ACTUAL I9 DIFFERENTIAL"
    )
    print(
        "=" * 120
    )

    print(
        "Expected specs:",
        len(
            specs
        ),
    )
    print(
        "Exact specs:",
        len(
            exact_specs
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
        "Actual I9 occurrences:",
        len(
            indexed_new_occurrences
        ),
    )
    print(
        "Actual but unexpected I9 occurrences:",
        len(
            unexpected
        ),
    )
    print(
        "Missing specs in Article 520:",
        len(
            missing_520
        ),
    )
    print(
        "Unexpected I9 occurrences in Article 520:",
        len(
            unexpected_520
        ),
    )

    print()
    print(
        "=" * 120
    )
    print(
        "2. ALL ACTUAL-BUT-UNEXPECTED I9 OCCURRENCES"
    )
    print(
        "=" * 120
    )

    for (
        article,
        index,
        occurrence,
    ) in unexpected:
        print(
            {
                "source_article":
                    article,
                "occurrence_index":
                    index,
                **occurrence_view(
                    occurrence
                ),
            }
        )

    print()
    print(
        "=" * 120
    )
    print(
        "3. ARTICLE 520 FOUR MISSING CONTRACTS - LOCAL DIAGNOSTIC"
    )
    print(
        "=" * 120
    )

    for order, spec in enumerate(
        missing_520,
        start=1,
    ):
        anchor_start = int(
            spec[
                "anchor_start"
            ]
        )
        anchor_end = int(
            spec[
                "anchor_end"
            ]
        )

        inferred_paragraph = (
            legal_addresses._subparagraph_containing_paragraph(
                article_520,
                anchor_start,
            )
        )

        paragraph_markers = list(
            legal_addresses._SUBPARAGRAPH_PARAGRAPH_START_RE.finditer(
                article_520[
                    :anchor_start
                ]
            )
        )

        raw_overlap = [
            occurrence
            for occurrence in raw_candidates_520
            if overlaps(
                occurrence.char_start,
                occurrence.char_end,
                anchor_start,
                anchor_end,
            )
        ]

        selected_overlap = [
            occurrence
            for occurrence in occurrences_by_article[
                "520"
            ]
            if (
                occurrence.detection_pattern
                in {
                    "subparagraph_internal",
                    "point_subparagraph",
                }
                and overlaps(
                    occurrence.char_start,
                    occurrence.char_end,
                    anchor_start,
                    anchor_end,
                )
            )
        ]

        nearest_unexpected = sorted(
            (
                occurrence
                for (
                    article,
                    _,
                    occurrence,
                ) in unexpected_520
            ),
            key=lambda occurrence: abs(
                occurrence.char_start
                - anchor_start
            ),
        )[
            :3
        ]

        print()
        print(
            "-" * 120
        )
        print(
            f"CASE {order}"
        )
        print(
            "Expected:",
            spec,
        )
        print(
            "Anchor text:",
            repr(
                article_520[
                    anchor_start:
                    anchor_end
                ]
            ),
        )
        print(
            "Containing paragraph inferred by production helper:",
            inferred_paragraph,
        )
        print(
            "Last paragraph-start markers seen by production regex:",
        )

        for marker in paragraph_markers[
            -6:
        ]:
            print(
                "  ",
                paragraph_marker_view(
                    marker,
                    article_520,
                ),
            )

        print(
            "Raw _subparagraph_candidates overlapping anchor:"
        )
        for occurrence in raw_overlap:
            print(
                "  ",
                occurrence_view(
                    occurrence
                ),
            )

        print(
            "Selected production I9 occurrences overlapping anchor:"
        )
        for occurrence in selected_overlap:
            print(
                "  ",
                occurrence_view(
                    occurrence
                ),
            )

        print(
            "Nearest unexpected I9 occurrences:"
        )
        for occurrence in nearest_unexpected:
            print(
                "  ",
                occurrence_view(
                    occurrence
                ),
            )

        print(
            "Context:",
            context(
                article_520,
                anchor_start,
                anchor_end,
                radius=240,
            ),
        )

    expected_missing_targets = Counter(
        {
            (
                "520",
                "5A",
                "3",
                "",
                "",
            ):
                2,
            (
                "520",
                "5A",
                "4",
                "",
                "",
            ):
                1,
            (
                "520",
                "5A",
                "2",
                "",
                "",
            ):
                1,
        }
    )

    observed_missing_targets = Counter(
        tuple(
            spec[
                "targets"
            ][
                0
            ]
        )
        for spec in missing_520
    )

    inferred_for_missing = [
        legal_addresses._subparagraph_containing_paragraph(
            article_520,
            int(
                spec[
                    "anchor_start"
                ]
            ),
        )
        for spec in missing_520
    ]

    checks = {
        "contract_specs_175":
            len(
                specs
            )
            == 175,

        "exact_specs_171":
            len(
                exact_specs
            )
            == 171,

        "missing_specs_exactly_4":
            len(
                missing_specs
            )
            == 4,

        "duplicate_specs_0":
            not duplicate_specs,

        "actual_i9_occurrences_175":
            len(
                indexed_new_occurrences
            )
            == 175,

        "unexpected_actual_exactly_4":
            len(
                unexpected
            )
            == 4,

        "all_missing_in_article_520":
            len(
                missing_520
            )
            == 4,

        "all_unexpected_in_article_520":
            len(
                unexpected_520
            )
            == 4,

        "missing_target_distribution_expected":
            observed_missing_targets
            == expected_missing_targets,

        "production_paragraph_inference_not_5a_for_missing":
            len(
                inferred_for_missing
            )
            == 4
            and any(
                str(
                    value
                    or ""
                ).upper()
                != "5A"
                for value in inferred_for_missing
            ),
    }

    print()
    print(
        "=" * 120
    )
    print(
        "4. ROOT-CAUSE SIGNAL"
    )
    print(
        "=" * 120
    )

    print(
        "Expected missing target distribution:",
        dict(
            expected_missing_targets
        ),
    )
    print(
        "Observed missing target distribution:",
        dict(
            observed_missing_targets
        ),
    )
    print(
        "Production containing-paragraph inference for the four missing anchors:",
        inferred_for_missing,
    )

    print()
    print(
        "=" * 120
    )
    print(
        "5. ASSERTIONS"
    )
    print(
        "=" * 120
    )

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    diagnostic_complete = all(
        value
        for name, value in checks.items()
        if name
        != "production_paragraph_inference_not_5a_for_missing"
    )

    print()
    print(
        "=" * 120
    )
    print(
        "6. RESULT"
    )
    print(
        "=" * 120
    )

    print(
        "Mismatch differential isolated:",
        "YES"
        if diagnostic_complete
        else "NO",
    )

    if checks[
        "production_paragraph_inference_not_5a_for_missing"
    ]:
        print(
            "Primary root-cause hypothesis:",
            "SUPPORTED - paragraph 5a is not recovered correctly by "
            "_subparagraph_containing_paragraph for at least one missing anchor.",
        )
    else:
        print(
            "Primary root-cause hypothesis:",
            "NOT PROVEN - inspect raw/selected overlap rows above before patching.",
        )

    print(
        "Production code modified: False"
    )
    print(
        "Network used: False"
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

    return 0 if diagnostic_complete else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
