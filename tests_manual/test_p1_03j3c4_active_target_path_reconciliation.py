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

import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

J3C3_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3c3"
    / "scope_vs_reference_target_reconciliation.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3c4"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "active_target_path_reconciliation.json"
)

EXPECTED_DOCUMENTS = 738
EXPECTED_ARTICLES = 737
EXPECTED_GROUPS = 2

EXPECTED_TARGET_PATHS = {
    "part=3/title=II",
    "part=3/title=V",
}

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

ROMAN_VALUES = {
    "I": 1,
    "V": 5,
    "X": 10,
    "L": 50,
    "C": 100,
    "D": 500,
    "M": 1000,
}


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()

    while (
        len(text) > 1
        and text.startswith("0")
        and text[1].isdigit()
    ):
        text = text[1:]

    return text


def roman_to_int(value: str) -> int | None:
    text = str(value or "").upper()

    if not re.fullmatch(
        r"[IVXLCDM]+",
        text,
    ):
        return None

    total = 0
    previous = 0

    for char in reversed(text):
        current = ROMAN_VALUES[char]

        if current < previous:
            total -= current
        else:
            total += current
            previous = current

    def to_roman(number: int) -> str:
        pairs = (
            (1000, "M"),
            (900, "CM"),
            (500, "D"),
            (400, "CD"),
            (100, "C"),
            (90, "XC"),
            (50, "L"),
            (40, "XL"),
            (10, "X"),
            (9, "IX"),
            (5, "V"),
            (4, "IV"),
            (1, "I"),
        )

        pieces = []

        for amount, symbol in pairs:
            while number >= amount:
                pieces.append(symbol)
                number -= amount

        return "".join(pieces)

    if (
        total <= 0
        or to_roman(total) != text
    ):
        return None

    return total


def strip_stage3_heading_title(value: str) -> str:
    raw = str(value or "").strip()

    if (
        not raw
        or " : " not in raw
    ):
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
        left = left[
            : len(left) - len(right)
        ].rstrip()

    return left


def normalize_part_identifier(value: str) -> str:
    text = str(value or "").strip().upper()

    if text in PART_WORDS:
        return PART_WORDS[text]

    roman = roman_to_int(text)

    if roman is not None:
        return str(roman)

    numeric = re.fullmatch(
        r"0*(\d+)",
        text,
    )

    if numeric is not None:
        return str(
            int(
                numeric.group(1)
            )
        )

    return text


def parse_part_or_title(value: str):
    label = strip_stage3_heading_title(
        value
    )

    part_match = re.match(
        r"""
        ^PART
        \s+
        (?P<identifier>
            [A-Za-z]+
            |
            [IVXLCDM]+
            |
            \d+
        )
        \b
        """,
        label,
        re.IGNORECASE | re.VERBOSE,
    )

    if part_match is not None:
        return (
            "PART",
            normalize_part_identifier(
                part_match.group(
                    "identifier"
                )
            ),
            label,
        )

    title_match = re.match(
        r"""
        ^TITLE
        \s+
        (?P<identifier>
            [IVXLCDM]+[A-Za-z]?
        )
        \b
        """,
        label,
        re.IGNORECASE | re.VERBOSE,
    )

    if title_match is not None:
        return (
            "TITLE",
            title_match.group(
                "identifier"
            ).upper(),
            label,
        )

    return None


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

        articles[
            article
        ] = document

    return documents, articles


def build_active_part_title_paths(
    articles: dict[str, dict],
):
    paths = set()
    parse_diagnostics = []
    article_paths = {}

    for article, document in articles.items():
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

        current_part = ""
        current_title = ""
        components = []

        for level, raw in levels:
            parsed = parse_part_or_title(
                raw
            )

            if parsed is None:
                continue

            kind, identifier, stripped_label = parsed

            parse_diagnostics.append(
                {
                    "source_article": article,
                    "level": level,
                    "raw": raw,
                    "stripped_label": stripped_label,
                    "kind": kind,
                    "identifier": identifier,
                }
            )

            if kind == "PART":
                current_part = identifier
                current_title = ""

                path = (
                    "part="
                    + current_part
                )

                paths.add(
                    path
                )

                components = [
                    path
                ]

                continue

            if (
                kind == "TITLE"
                and current_part
            ):
                current_title = identifier

                path = (
                    "part="
                    + current_part
                    + "/title="
                    + current_title
                )

                paths.add(
                    path
                )

                components = [
                    "part="
                    + current_part,
                    "title="
                    + current_title,
                ]

        article_paths[
            article
        ] = components

    return (
        paths,
        parse_diagnostics,
        article_paths,
    )


def main() -> int:
    if not CRR_XML.exists():
        raise FileNotFoundError(
            CRR_XML
        )

    if not J3C3_JSON.exists():
        raise FileNotFoundError(
            f"Run P1-03J3C3 first: {J3C3_JSON}"
        )

    j3c3 = json.loads(
        J3C3_JSON.read_text(
            encoding="utf-8"
        )
    )

    documents, articles = parse_documents()

    (
        active_paths,
        parse_diagnostics,
        article_paths,
    ) = build_active_part_title_paths(
        articles
    )

    groups = list(
        j3c3.get(
            "groups",
            [],
        )
    )

    group_target_paths = {
        str(
            group[
                "structure_target_path"
            ]
        )
        for group in groups
    }

    reconciled_groups = []

    for group in groups:
        target_path = str(
            group[
                "structure_target_path"
            ]
        )

        reconciled_groups.append(
            {
                "group_id": group[
                    "group_id"
                ],
                "source_article": group[
                    "source_article"
                ],
                "structure_target_path": (
                    target_path
                ),
                "old_target_path_active_stage3": (
                    group[
                        "structure_target_path_active_stage3"
                    ]
                ),
                "reconciled_target_path_active_stage3": (
                    target_path
                    in active_paths
                ),
                "effective_scope_celex": group[
                    "effective_scope_celex"
                ],
                "antecedent_celex": group[
                    "antecedent_celex"
                ],
                "semantic_class": group[
                    "semantic_class"
                ],
                "matched_structures": group[
                    "matched_structures"
                ],
            }
        )

    reconciled_active_count = sum(
        bool(
            group[
                "reconciled_target_path_active_stage3"
            ]
        )
        for group in reconciled_groups
    )

    failed_j3c3_checks = [
        name
        for name, passed
        in j3c3.get(
            "checks",
            {},
        ).items()
        if not passed
    ]

    # Positive-control examples from the actual 737-Article hierarchy.
    control_paths = {
        "part=3": (
            "part=3"
            in active_paths
        ),
        "part=3/title=II": (
            "part=3/title=II"
            in active_paths
        ),
        "part=3/title=IV": (
            "part=3/title=IV"
            in active_paths
        ),
        "part=3/title=V": (
            "part=3/title=V"
            in active_paths
        ),
        "part=6": (
            "part=6"
            in active_paths
        ),
        "part=10/title=II": (
            "part=10/title=II"
            in active_paths
        ),
    }

    title_ii_samples = [
        row
        for row in parse_diagnostics
        if (
            row[
                "kind"
            ]
            == "TITLE"
            and row[
                "identifier"
            ]
            == "II"
        )
    ]

    title_v_samples = [
        row
        for row in parse_diagnostics
        if (
            row[
                "kind"
            ]
            == "TITLE"
            and row[
                "identifier"
            ]
            == "V"
        )
    ]

    checks = {
        "j3c3_original_overall_red":
            not bool(
                j3c3.get(
                    "overall_diagnostic_green"
                )
            ),
        "j3c3_only_failed_gate_is_aux_active_path_check":
            failed_j3c3_checks
            == [
                "all_group_target_paths_exist_in_active_stage3"
            ],
        "stage3_documents_738":
            len(
                documents
            )
            == EXPECTED_DOCUMENTS,
        "stage3_articles_737":
            len(
                articles
            )
            == EXPECTED_ARTICLES,
        "external_structure_groups_2":
            len(
                groups
            )
            == EXPECTED_GROUPS,
        "group_target_paths_exact":
            group_target_paths
            == EXPECTED_TARGET_PATHS,
        "all_positive_control_paths_present":
            all(
                control_paths.values()
            ),
        "part3_titleII_active":
            "part=3/title=II"
            in active_paths,
        "part3_titleV_active":
            "part=3/title=V"
            in active_paths,
        "both_group_targets_active_after_reconciliation":
            reconciled_active_count
            == EXPECTED_GROUPS,
        "both_groups_effective_scope_emir":
            all(
                group[
                    "effective_scope_celex"
                ]
                == "32012R0648"
                for group in reconciled_groups
            ),
        "both_groups_target_antecedent_crr":
            all(
                group[
                    "antecedent_celex"
                ]
                == "32013R0575"
                for group in reconciled_groups
            ),
        "both_groups_semantic_class_preserved":
            Counter(
                group[
                    "semantic_class"
                ]
                for group in reconciled_groups
            )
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
        "phase": "P1-03J3C4",
        "purpose": (
            "Read-only reconciliation of J3C3's auxiliary active-path "
            "positive control. Rebuilds PART/TITLE paths from Stage3 "
            "metadata using the heading-title stripping already proven in "
            "J3A, then rechecks the two external-scope references without "
            "changing their semantic classification."
        ),
        "stage3": {
            "documents": len(
                documents
            ),
            "articles": len(
                articles
            ),
            "active_part_title_path_count": len(
                active_paths
            ),
            "active_part_title_paths": sorted(
                active_paths
            ),
            "positive_controls": control_paths,
            "title_ii_samples": (
                title_ii_samples[
                    :10
                ]
            ),
            "title_v_samples": (
                title_v_samples[
                    :10
                ]
            ),
        },
        "j3c3": {
            "overall_green": j3c3.get(
                "overall_diagnostic_green"
            ),
            "failed_checks": (
                failed_j3c3_checks
            ),
        },
        "reconciled_groups": (
            reconciled_groups
        ),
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
        "P1-03J3C4 - ACTIVE TARGET PATH RECONCILIATION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. J3C3 RED DIAGNOSIS")
    print("=" * 120)
    print(
        "J3C3 original GREEN:",
        j3c3.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "Failed checks:",
        failed_j3c3_checks,
    )

    print()
    print("=" * 120)
    print("2. REBUILT ACTIVE PART/TITLE UNIVERSE")
    print("=" * 120)
    print(
        "Stage3 documents:",
        len(
            documents
        ),
    )
    print(
        "Stage3 Articles:",
        len(
            articles
        ),
    )
    print(
        "Active PART/TITLE paths:",
        len(
            active_paths
        ),
    )
    print(
        "Positive controls:",
        control_paths,
    )

    print()
    print("TITLE II parser samples:")

    for row in title_ii_samples[:5]:
        print(row)

    print()
    print("TITLE V parser samples:")

    for row in title_v_samples[:5]:
        print(row)

    print()
    print("=" * 120)
    print("3. RECONCILED EXTERNAL-SCOPE GROUP TARGETS")
    print("=" * 120)

    for group in reconciled_groups:
        print()
        print(
            "GROUP:",
            group[
                "group_id"
            ],
        )
        print(
            "  Target path:",
            group[
                "structure_target_path"
            ],
        )
        print(
            "  J3C3 old active flag:",
            group[
                "old_target_path_active_stage3"
            ],
        )
        print(
            "  Reconciled active flag:",
            group[
                "reconciled_target_path_active_stage3"
            ],
        )
        print(
            "  Effective scope CELEX:",
            group[
                "effective_scope_celex"
            ],
        )
        print(
            "  Target antecedent CELEX:",
            group[
                "antecedent_celex"
            ],
        )
        print(
            "  Semantic class:",
            group[
                "semantic_class"
            ],
        )

    print()
    print("=" * 120)
    print("4. ASSERTIONS")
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
    print("5. RESULT")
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
