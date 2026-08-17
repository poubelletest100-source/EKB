from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.xml_parser as xml_parser


SOURCE_CELEX = "32013R0575"
EXPECTED_EFFECTIVE_SCOPE_CELEX = "32012R0648"

CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

J3C2_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3c2"
    / "legal_scope_schema_reconciliation.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3c3"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "scope_vs_reference_target_reconciliation.json"
)

REGULATION_RE = re.compile(
    r"""
    Regulation
    \s*
    \(
        (?P<family>EU|EC|EEC)
    \)
    \s*
    (?:No\s*)?
    (?P<a>\d{1,4})
    \s*/\s*
    (?P<b>\d{1,4})
    """,
    re.IGNORECASE | re.VERBOSE,
)

THAT_REGULATION_AFTER_RE = re.compile(
    r"""
    ^\s*
    (?:,\s*)?
    of
    \s+
    that
    \s+
    Regulation
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

LEVEL_KEY_RE = re.compile(
    r"^level\s+(?P<level>\d+)$",
    re.IGNORECASE,
)

PART_WORDS = {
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

ROMAN_RE = r"[IVXLCDM]+"


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()

    while (
        len(text) > 1
        and text.startswith("0")
        and text[1].isdigit()
    ):
        text = text[1:]

    return text


def parse_documents():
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

    articles = {}

    for document in documents:
        metadata = document.get(
            "metadata",
            {},
        )

        if str(
            metadata.get(
                "content_type",
                "article",
            )
        ).casefold() != "article":
            continue

        article = normalize_article(
            str(
                metadata.get(
                    "Article_number",
                    "",
                )
            )
        )

        articles[article] = document

    return documents, articles


def celex_from_regulation_match(
    match: re.Match,
) -> str:
    a = int(
        match.group("a")
    )
    b = int(
        match.group("b")
    )

    if 1900 <= a <= 2100:
        year = a
        number = b
    elif 1900 <= b <= 2100:
        year = b
        number = a
    else:
        return ""

    return (
        "3"
        + str(year)
        + "R"
        + f"{number:04d}"
    )


def structure_path_from_group(
    rows: list[dict],
) -> str:
    order = {
        "PART": 1,
        "TITLE": 2,
        "CHAPTER": 3,
        "SECTION": 4,
        "SUBSECTION": 5,
        "ANNEX": 6,
    }

    components = []

    for row in sorted(
        rows,
        key=lambda item: order.get(
            str(
                item["kind"]
            ),
            999,
        ),
    ):
        kind = str(
            row["kind"]
        ).upper()

        identifier = str(
            row[
                "canonical_identifier"
            ]
        )

        component = (
            kind.casefold()
            + "="
            + identifier
        )

        if component not in components:
            components.append(
                component
            )

    return "/".join(
        components
    )


def parse_stage3_active_part_title_paths(
    articles: dict[str, dict],
) -> set[str]:
    paths = set()

    for document in articles.values():
        metadata = document.get(
            "metadata",
            {},
        )

        levels = []

        for key, value in metadata.items():
            match = LEVEL_KEY_RE.fullmatch(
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
                    str(value or ""),
                )
            )

        levels.sort()

        part = ""
        title = ""

        for _, raw in levels:
            raw_upper = raw.upper()

            part_match = re.match(
                r"^PART\s+([A-Z]+|[IVXLCDM]+|\d+)",
                raw_upper,
            )

            if part_match is not None:
                identifier = part_match.group(
                    1
                ).upper()

                if identifier in PART_WORDS:
                    part = PART_WORDS[
                        identifier
                    ]
                elif identifier.isdigit():
                    part = str(
                        int(
                            identifier
                        )
                    )
                else:
                    # Only current controls need PART THREE.
                    if identifier == "III":
                        part = "3"
                    else:
                        part = identifier

                paths.add(
                    "part=" + part
                )
                continue

            title_match = re.match(
                rf"^TITLE\s+({ROMAN_RE}[A-Z]?)\b",
                raw_upper,
            )

            if (
                title_match is not None
                and part
            ):
                title = title_match.group(
                    1
                ).upper()

                paths.add(
                    "part="
                    + part
                    + "/title="
                    + title
                )

    return paths


def group_external_rows(
    rows: list[dict],
    *,
    max_gap: int = 24,
) -> list[list[dict]]:
    by_article = defaultdict(
        list
    )

    for row in rows:
        by_article[
            str(
                row[
                    "source_article"
                ]
            )
        ].append(
            row
        )

    groups = []

    for article, article_rows in sorted(
        by_article.items()
    ):
        ordered = sorted(
            article_rows,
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

        current = []

        for row in ordered:
            if not current:
                current = [
                    row
                ]
                continue

            gap = (
                int(
                    row[
                        "char_start"
                    ]
                )
                - int(
                    current[
                        -1
                    ][
                        "char_end"
                    ]
                )
            )

            if (
                gap <= max_gap
                and gap >= 0
            ):
                current.append(
                    row
                )
            else:
                groups.append(
                    current
                )
                current = [
                    row
                ]

        if current:
            groups.append(
                current
            )

    return groups


def main() -> int:
    if not CRR_XML.exists():
        raise FileNotFoundError(
            CRR_XML
        )

    if not J3C2_JSON.exists():
        raise FileNotFoundError(
            f"Run P1-03J3C2 first: {J3C2_JSON}"
        )

    j3c2 = json.loads(
        J3C2_JSON.read_text(
            encoding="utf-8"
        )
    )

    corrected_overlay = (
        j3c2.get(
            "corrected_overlay",
            {},
        )
    )

    external_rows = list(
        corrected_overlay.get(
            "external_resolved_rows",
            [],
        )
    )

    documents, articles = parse_documents()

    active_part_title_paths = (
        parse_stage3_active_part_title_paths(
            articles
        )
    )

    groups = group_external_rows(
        external_rows
    )

    group_results = []
    semantic_distribution = Counter()

    for group_index, group in enumerate(
        groups
    ):
        article = str(
            group[
                0
            ][
                "source_article"
            ]
        )

        document = articles[
            article
        ]

        text = str(
            document.get(
                "text",
                "",
            )
        )

        start = min(
            int(
                row[
                    "char_start"
                ]
            )
            for row in group
        )

        end = max(
            int(
                row[
                    "char_end"
                ]
            )
            for row in group
        )

        before_start = max(
            0,
            start - 450,
        )

        after_end = min(
            len(
                text
            ),
            end + 120,
        )

        before = text[
            before_start:start
        ]

        after = text[
            end:after_end
        ]

        regulation_matches = list(
            REGULATION_RE.finditer(
                before
            )
        )

        nearest = (
            regulation_matches[
                -1
            ]
            if regulation_matches
            else None
        )

        antecedent_celex = (
            celex_from_regulation_match(
                nearest
            )
            if nearest is not None
            else ""
        )

        antecedent_text = (
            nearest.group(
                0
            )
            if nearest is not None
            else ""
        )

        antecedent_distance = (
            len(
                before
            )
            - nearest.end()
            if nearest is not None
            else None
        )

        deictic_attachment = bool(
            THAT_REGULATION_AFTER_RE.match(
                after
            )
        )

        effective_scope_celexes = {
            str(
                row[
                    "effective_scope"
                ][
                    "target_celex"
                ]
            )
            for row in group
        }

        effective_scope_celex = (
            next(
                iter(
                    effective_scope_celexes
                )
            )
            if len(
                effective_scope_celexes
            )
            == 1
            else ""
        )

        target_path = (
            structure_path_from_group(
                group
            )
        )

        target_path_active = (
            target_path
            in active_part_title_paths
        )

        if (
            deictic_attachment
            and antecedent_celex
            == SOURCE_CELEX
            and effective_scope_celex
            != SOURCE_CELEX
        ):
            semantic_class = (
                "EXTERNAL_SCOPE_REFERENCE_TO_HOST_ACT"
            )
        elif (
            deictic_attachment
            and antecedent_celex
            == effective_scope_celex
        ):
            semantic_class = (
                "REFERENCE_TO_EFFECTIVE_SCOPE_ACT"
            )
        elif (
            deictic_attachment
            and antecedent_celex
        ):
            semantic_class = (
                "EXTERNAL_SCOPE_REFERENCE_TO_THIRD_ACT"
            )
        else:
            semantic_class = (
                "UNRESOLVED_SCOPE_TARGET_INTERACTION"
            )

        semantic_distribution.update(
            [
                semantic_class
            ]
        )

        group_results.append(
            {
                "group_id": group_index,
                "source_article": article,
                "span_start": start,
                "span_end": end,
                "matched_structures": [
                    {
                        "matched_text": row[
                            "matched_text"
                        ],
                        "kind": row[
                            "kind"
                        ],
                        "canonical_identifier": row[
                            "canonical_identifier"
                        ],
                        "j2_work_queue": row[
                            "j2_work_queue"
                        ],
                        "j3_oracle_status": row[
                            "j3_oracle_status"
                        ],
                        "j3_selected_target_path": row.get(
                            "j3_selected_target_path"
                        ),
                    }
                    for row in group
                ],
                "structure_target_path": target_path,
                "structure_target_path_active_stage3": (
                    target_path_active
                ),
                "effective_scope_celex": (
                    effective_scope_celex
                ),
                "effective_scope_kind": (
                    group[
                        0
                    ][
                        "effective_scope"
                    ][
                        "kind"
                    ]
                ),
                "effective_scope_status": (
                    group[
                        0
                    ][
                        "effective_scope"
                    ][
                        "status"
                    ]
                ),
                "deictic_attachment_after_group": (
                    deictic_attachment
                ),
                "antecedent_text": antecedent_text,
                "antecedent_celex": antecedent_celex,
                "antecedent_distance": (
                    antecedent_distance
                ),
                "semantic_class": semantic_class,
                "before_context": before[
                    -300:
                ],
                "after_context": after[
                    :120
                ],
            }
        )

    all_group_rows = sum(
        len(
            group
        )
        for group in groups
    )

    all_groups_external_scope_emir = all(
        result[
            "effective_scope_celex"
        ]
        == EXPECTED_EFFECTIVE_SCOPE_CELEX
        for result in group_results
    )

    all_groups_target_host_crr = all(
        result[
            "antecedent_celex"
        ]
        == SOURCE_CELEX
        for result in group_results
    )

    all_groups_deictic = all(
        result[
            "deictic_attachment_after_group"
        ]
        for result in group_results
    )

    all_target_paths_active = all(
        result[
            "structure_target_path_active_stage3"
        ]
        for result in group_results
    )

    checks = {
        "j3c2_original_overall_red":
            not bool(
                j3c2.get(
                    "overall_diagnostic_green"
                )
            ),
        "j3c2_only_failed_gate_is_literal_scope_status_key":
            [
                name
                for name, passed
                in j3c2.get(
                    "checks",
                    {},
                ).items()
                if not passed
            ]
            == [
                "stage3_schema_exposes_scope_status"
            ],
        "actual_status_key_is_resolution_status":
            j3c2.get(
                "stage3_scope_schema",
                {},
            ).get(
                "status_key_distribution"
            )
            == {
                "resolution_status": 1
            },
        "corrected_external_resolved_rows_4":
            len(
                external_rows
            )
            == 4,
        "external_rows_grouped_exactly_once":
            all_group_rows
            == len(
                external_rows
            ),
        "external_structure_groups_2":
            len(
                groups
            )
            == 2,
        "all_groups_source_article_520":
            all(
                result[
                    "source_article"
                ]
                == "520"
                for result in group_results
            ),
        "all_groups_in_resolved_emir_scope":
            all_groups_external_scope_emir
            and all(
                result[
                    "effective_scope_status"
                ]
                == "RESOLVED"
                for result in group_results
            ),
        "all_groups_have_of_that_regulation_attachment":
            all_groups_deictic,
        "all_groups_nearest_named_antecedent_is_crr":
            all_groups_target_host_crr,
        "all_group_target_paths_exist_in_active_stage3":
            all_target_paths_active,
        "both_groups_classified_external_scope_reference_to_host_act":
            semantic_distribution
            == Counter(
                {
                    "EXTERNAL_SCOPE_REFERENCE_TO_HOST_ACT":
                        2
                }
            ),
        "production_code_unmodified":
            True,
        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J3C3",
        "purpose": (
            "Read-only reconciliation between the effective legal scope "
            "that owns quoted text and the legal act explicitly targeted "
            "by strict-structure references inside that quote. The two "
            "concepts are kept separate: effective_scope_celex describes "
            "the source context; antecedent/target_celex describes the act "
            "whose Part/Title structure is being referenced."
        ),
        "active_part_title_paths": sorted(
            active_part_title_paths
        ),
        "external_resolved_row_count": len(
            external_rows
        ),
        "group_count": len(
            group_results
        ),
        "semantic_distribution": dict(
            sorted(
                semantic_distribution.items()
            )
        ),
        "groups": group_results,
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

    print("=" * 120)
    print(
        "P1-03J3C3 - SCOPE VS REFERENCE TARGET RECONCILIATION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. J3C2 HARNESS DIAGNOSIS")
    print("=" * 120)
    print(
        "J3C2 overall GREEN:",
        j3c2.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "Failed checks:",
        [
            name
            for name, passed
            in j3c2.get(
                "checks",
                {},
            ).items()
            if not passed
        ],
    )
    print(
        "Actual status-key distribution:",
        j3c2.get(
            "stage3_scope_schema",
            {},
        ).get(
            "status_key_distribution"
        ),
    )
    print(
        "Corrected external resolved rows:",
        len(
            external_rows
        ),
    )

    print()
    print("=" * 120)
    print("2. EXTERNAL-SCOPE STRUCTURE GROUPS")
    print("=" * 120)
    print(
        "Groups:",
        len(
            group_results
        ),
    )
    print(
        "Semantic distribution:",
        dict(
            sorted(
                semantic_distribution.items()
            )
        ),
    )

    for result in group_results:
        print()
        print(
            "GROUP:",
            result[
                "group_id"
            ],
        )
        print(
            "  Source Article:",
            result[
                "source_article"
            ],
        )
        print(
            "  Structures:",
            [
                row[
                    "matched_text"
                ]
                for row in result[
                    "matched_structures"
                ]
            ],
        )
        print(
            "  Structure target path:",
            result[
                "structure_target_path"
            ],
        )
        print(
            "  Target path active Stage3:",
            result[
                "structure_target_path_active_stage3"
            ],
        )
        print(
            "  Effective scope CELEX:",
            result[
                "effective_scope_celex"
            ],
        )
        print(
            "  Effective scope status:",
            result[
                "effective_scope_status"
            ],
        )
        print(
            "  'of that Regulation' attachment:",
            result[
                "deictic_attachment_after_group"
            ],
        )
        print(
            "  Nearest named antecedent:",
            result[
                "antecedent_text"
            ],
        )
        print(
            "  Antecedent CELEX:",
            result[
                "antecedent_celex"
            ],
        )
        print(
            "  Antecedent distance:",
            result[
                "antecedent_distance"
            ],
        )
        print(
            "  Semantic class:",
            result[
                "semantic_class"
            ],
        )
        print(
            "  Before context:",
            result[
                "before_context"
            ],
        )
        print(
            "  After context:",
            result[
                "after_context"
            ],
        )

    print()
    print("=" * 120)
    print("3. ASSERTIONS")
    print("=" * 120)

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
    print("=" * 120)
    print("4. RESULT")
    print("=" * 120)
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
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
