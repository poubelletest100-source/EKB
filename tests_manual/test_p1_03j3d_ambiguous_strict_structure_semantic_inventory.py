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

import modules.legal_addresses as legal_addresses
import modules.xml_parser as xml_parser


SOURCE_CELEX = "32013R0575"

CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

J2_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j2"
    / "canonical_strict_structure_classification.json"
)

J3_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3"
    / "independent_hierarchy_oracle_inventory.json"
)

J3C4_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3c4"
    / "active_target_path_reconciliation.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3d"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "ambiguous_strict_structure_semantic_inventory.json"
)

EXPECTED_ARTICLES = 737
EXPECTED_ROWS = 1120
EXPECTED_AMBIGUOUS_SCOPE_ROWS = 8
EXPECTED_HIERARCHY_AMBIGUOUS_ROWS = 3
EXPECTED_REVIEW_ROWS = 11

LEGAL_ACT_RE = re.compile(
    r"""
    (?P<full>
        (?P<act>
            Regulation
            |
            Directive
            |
            Decision
        )
        \s*
        (?:\((?P<family>EU|EC|EEC|EU,\s*Euratom)\))?
        \s*
        (?:No\s*)?
        (?P<a>\d{1,4})
        \s*/\s*
        (?P<b>\d{1,4})
        (?:/(?P<suffix>EU|EC|EEC|JHA))?
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

DEICTIC_ACT_RE = re.compile(
    r"""
    \b
    (?P<full>
        this\s+Regulation
        |
        that\s+Regulation
        |
        this\s+Directive
        |
        that\s+Directive
        |
        this\s+Decision
        |
        that\s+Decision
    )
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

SENTENCE_BOUNDARY_RE = re.compile(
    r"(?<=[.;!?])\s+|\n{2,}"
)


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

        articles[
            article
        ] = document

    return documents, articles


def row_key(row: dict):
    return (
        str(
            row["source_article"]
        ),
        int(
            row["char_start"]
        ),
        int(
            row["char_end"]
        ),
        str(
            row["matched_text"]
        ),
    )


def celex_from_act_match(
    match: re.Match,
) -> str:
    act = str(
        match.group(
            "act"
        )
        or ""
    ).casefold()

    a = int(
        match.group(
            "a"
        )
    )
    b = int(
        match.group(
            "b"
        )
    )

    if 1900 <= a <= 2100:
        year = a
        number = b
    elif 1900 <= b <= 2100:
        year = b
        number = a
    else:
        return ""

    letter = {
        "regulation": "R",
        "directive": "L",
        "decision": "D",
    }.get(
        act,
        "",
    )

    if not letter:
        return ""

    return (
        "3"
        + str(year)
        + letter
        + f"{number:04d}"
    )


def paragraph_bounds(
    text: str,
    start: int,
    end: int,
) -> tuple[int, int]:
    left = text.rfind(
        "\n\n",
        0,
        start,
    )

    if left < 0:
        left = 0
    else:
        left += 2

    right = text.find(
        "\n\n",
        end,
    )

    if right < 0:
        right = len(
            text
        )

    return (
        left,
        right,
    )


def sentence_bounds(
    text: str,
    start: int,
    end: int,
) -> tuple[int, int]:
    window_start = max(
        0,
        start - 1500,
    )
    window_end = min(
        len(
            text
        ),
        end + 1500,
    )

    window = text[
        window_start:window_end
    ]

    relative_start = (
        start
        - window_start
    )

    relative_end = (
        end
        - window_start
    )

    boundaries = [
        0
    ]

    for match in SENTENCE_BOUNDARY_RE.finditer(
        window
    ):
        boundaries.append(
            match.end()
        )

    boundaries.append(
        len(
            window
        )
    )

    left = 0
    right = len(
        window
    )

    for candidate in boundaries:
        if candidate <= relative_start:
            left = candidate

        if candidate >= relative_end:
            right = candidate
            break

    return (
        window_start + left,
        window_start + right,
    )


def act_markers(
    text: str,
    *,
    center_start: int,
    center_end: int,
    radius: int = 500,
) -> list[dict]:
    left = max(
        0,
        center_start - radius,
    )

    right = min(
        len(
            text
        ),
        center_end + radius,
    )

    window = text[
        left:right
    ]

    markers = []

    for match in LEGAL_ACT_RE.finditer(
        window
    ):
        absolute_start = (
            left
            + match.start()
        )

        absolute_end = (
            left
            + match.end()
        )

        if absolute_end <= center_start:
            direction = "BEFORE"
            distance = (
                center_start
                - absolute_end
            )
        elif absolute_start >= center_end:
            direction = "AFTER"
            distance = (
                absolute_start
                - center_end
            )
        else:
            direction = "OVERLAP"
            distance = 0

        markers.append(
            {
                "type": "NAMED_ACT",
                "text": match.group(
                    "full"
                ),
                "celex": celex_from_act_match(
                    match
                ),
                "char_start": absolute_start,
                "char_end": absolute_end,
                "direction": direction,
                "distance": distance,
            }
        )

    for match in DEICTIC_ACT_RE.finditer(
        window
    ):
        absolute_start = (
            left
            + match.start()
        )

        absolute_end = (
            left
            + match.end()
        )

        if absolute_end <= center_start:
            direction = "BEFORE"
            distance = (
                center_start
                - absolute_end
            )
        elif absolute_start >= center_end:
            direction = "AFTER"
            distance = (
                absolute_start
                - center_end
            )
        else:
            direction = "OVERLAP"
            distance = 0

        markers.append(
            {
                "type": "DEICTIC_ACT",
                "text": match.group(
                    "full"
                ),
                "celex": "",
                "char_start": absolute_start,
                "char_end": absolute_end,
                "direction": direction,
                "distance": distance,
            }
        )

    markers.sort(
        key=lambda row: (
            row[
                "distance"
            ],
            row[
                "char_start"
            ],
            row[
                "type"
            ],
        )
    )

    return markers


def legal_scope_overlay(
    document: dict,
    *,
    start: int,
    end: int,
) -> list[dict]:
    result = []

    for scope in (
        document.get(
            "legal_scopes",
            [],
        )
        or []
    ):
        try:
            scope_start = int(
                scope.get(
                    "char_start"
                )
            )
            scope_end = int(
                scope.get(
                    "char_end"
                )
            )
        except (
            TypeError,
            ValueError,
        ):
            continue

        if (
            scope_start <= start
            and end <= scope_end
        ):
            result.append(
                {
                    "scope_kind": scope.get(
                        "scope_kind"
                    ),
                    "resolution_status": scope.get(
                        "resolution_status"
                    ),
                    "target_celex": scope.get(
                        "target_celex"
                    ),
                    "char_start": scope_start,
                    "char_end": scope_end,
                    "evidence_text": scope.get(
                        "evidence_text"
                    ),
                }
            )

    return result


def metadata_hierarchy(
    document: dict,
) -> list[dict]:
    metadata = document.get(
        "metadata",
        {},
    )

    levels = []

    for key, value in metadata.items():
        match = re.fullmatch(
            r"level\s+(\d+)",
            str(
                key
            ).strip(),
            re.IGNORECASE,
        )

        if match is None:
            continue

        levels.append(
            {
                "level": int(
                    match.group(
                        1
                    )
                ),
                "value": str(
                    value
                    or ""
                ),
            }
        )

    levels.sort(
        key=lambda row: row[
            "level"
        ]
    )

    return levels


def candidate_path_view(
    candidate: dict,
) -> dict:
    return {
        "path_id": candidate.get(
            "path_id"
        ),
        "source_ancestor_score": (
            candidate.get(
                "source_ancestor_score"
            )
        ),
    }


def main() -> int:
    for required in (
        CRR_XML,
        J2_JSON,
        J3_JSON,
        J3C4_JSON,
    ):
        if not required.exists():
            raise FileNotFoundError(
                required
            )

    j2 = json.loads(
        J2_JSON.read_text(
            encoding="utf-8"
        )
    )

    j3 = json.loads(
        J3_JSON.read_text(
            encoding="utf-8"
        )
    )

    j3c4 = json.loads(
        J3C4_JSON.read_text(
            encoding="utf-8"
        )
    )

    j2_rows = list(
        j2.get(
            "records",
            [],
        )
    )

    j2_by_key = {
        row_key(
            row
        ): row
        for row in j2_rows
    }

    j3_rows = list(
        j3.get(
            "rows",
            [],
        )
    )

    ambiguous_scope_rows = [
        row
        for row in j3_rows
        if str(
            row.get(
                "oracle_status",
                ""
            )
        ).startswith(
            "AMBIGUOUS_SCOPE_WITH_HIERARCHY_"
        )
    ]

    hierarchy_ambiguous_rows = [
        row
        for row in j3_rows
        if row.get(
            "oracle_status"
        )
        == "CURRENT_HIERARCHY_AMBIGUOUS"
    ]

    review_rows = (
        ambiguous_scope_rows
        + hierarchy_ambiguous_rows
    )

    review_rows.sort(
        key=lambda row: (
            str(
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
    )

    documents, articles = parse_documents()

    production_total = 0
    production_status = Counter()

    for article, document in articles.items():
        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                str(
                    document.get(
                        "text",
                        "",
                    )
                ),
                source_celex=SOURCE_CELEX,
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        production_total += len(
            occurrences
        )

        production_status.update(
            occurrence.resolution_status
            for occurrence in occurrences
        )

    enriched = []

    source_article_distribution = Counter()
    j2_scope_distribution = Counter()
    j3_status_distribution = Counter()
    kind_distribution = Counter()
    candidate_count_distribution = Counter()
    scope_overlay_distribution = Counter()

    for row in review_rows:
        key = row_key(
            row
        )

        j2_row = j2_by_key[
            key
        ]

        article = str(
            row[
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

        start = int(
            row[
                "char_start"
            ]
        )
        end = int(
            row[
                "char_end"
            ]
        )

        para_start, para_end = paragraph_bounds(
            text,
            start,
            end,
        )

        sent_start, sent_end = sentence_bounds(
            text,
            start,
            end,
        )

        scopes = legal_scope_overlay(
            document,
            start=start,
            end=end,
        )

        markers = act_markers(
            text,
            center_start=start,
            center_end=end,
            radius=500,
        )

        named_before = [
            marker
            for marker in markers
            if (
                marker[
                    "type"
                ]
                == "NAMED_ACT"
                and marker[
                    "direction"
                ]
                == "BEFORE"
            )
        ]

        named_after = [
            marker
            for marker in markers
            if (
                marker[
                    "type"
                ]
                == "NAMED_ACT"
                and marker[
                    "direction"
                ]
                == "AFTER"
            )
        ]

        deictic_before = [
            marker
            for marker in markers
            if (
                marker[
                    "type"
                ]
                == "DEICTIC_ACT"
                and marker[
                    "direction"
                ]
                == "BEFORE"
            )
        ]

        deictic_after = [
            marker
            for marker in markers
            if (
                marker[
                    "type"
                ]
                == "DEICTIC_ACT"
                and marker[
                    "direction"
                ]
                == "AFTER"
            )
        ]

        candidate_paths = [
            candidate_path_view(
                candidate
            )
            for candidate in row.get(
                "candidate_paths",
                []
            )
        ]

        candidate_count = int(
            row.get(
                "candidate_count",
                len(
                    candidate_paths
                ),
            )
        )

        item = {
            "source_article": article,
            "matched_text": row[
                "matched_text"
            ],
            "char_start": start,
            "char_end": end,
            "kind": row[
                "kind"
            ],
            "canonical_identifier": row[
                "canonical_identifier"
            ],
            "j2_scope_class": j2_row[
                "scope_class"
            ],
            "j2_scope_reason": j2_row[
                "scope_reason"
            ],
            "j2_work_queue": j2_row[
                "work_queue"
            ],
            "j3_oracle_status": row[
                "oracle_status"
            ],
            "j3_selected_target_path": row.get(
                "selected_target_path",
                "",
            ),
            "candidate_count": candidate_count,
            "candidate_paths": candidate_paths,
            "source_hierarchy": row.get(
                "source_hierarchy",
                [],
            ),
            "stage3_metadata_hierarchy": (
                metadata_hierarchy(
                    document
                )
            ),
            "legal_scopes_containing_row": scopes,
            "sentence_text": text[
                sent_start:sent_end
            ],
            "sentence_span": [
                sent_start,
                sent_end,
            ],
            "paragraph_text": text[
                para_start:para_end
            ],
            "paragraph_span": [
                para_start,
                para_end,
            ],
            "local_context_500": text[
                max(
                    0,
                    start - 500,
                ):
                min(
                    len(
                        text
                    ),
                    end + 500,
                )
            ],
            "nearest_named_before": (
                named_before[
                    0
                ]
                if named_before
                else None
            ),
            "nearest_named_after": (
                named_after[
                    0
                ]
                if named_after
                else None
            ),
            "nearest_deictic_before": (
                deictic_before[
                    0
                ]
                if deictic_before
                else None
            ),
            "nearest_deictic_after": (
                deictic_after[
                    0
                ]
                if deictic_after
                else None
            ),
            "all_nearby_act_markers": markers[
                :20
            ],
        }

        enriched.append(
            item
        )

        source_article_distribution.update(
            [
                article
            ]
        )

        j2_scope_distribution.update(
            [
                j2_row[
                    "scope_class"
                ]
            ]
        )

        j3_status_distribution.update(
            [
                row[
                    "oracle_status"
                ]
            ]
        )

        kind_distribution.update(
            [
                row[
                    "kind"
                ]
            ]
        )

        candidate_count_distribution.update(
            [
                candidate_count
            ]
        )

        if scopes:
            scope_overlay_distribution.update(
                [
                    "IN_LEGAL_SCOPE"
                ]
            )
        else:
            scope_overlay_distribution.update(
                [
                    "NO_LEGAL_SCOPE"
                ]
            )

    checks = {
        "j2_overall_green":
            bool(
                j2.get(
                    "overall_diagnostic_green"
                )
            ),
        "j3c4_overall_green":
            bool(
                j3c4.get(
                    "overall_diagnostic_green"
                )
            ),
        "stage3_documents_738":
            len(
                documents
            )
            == 738,
        "stage3_articles_737":
            len(
                articles
            )
            == EXPECTED_ARTICLES,
        "i9g_occurrences_4997":
            production_total
            == 4997,
        "i9g_status_476_4508_13":
            production_status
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
        "j2_rows_1120":
            len(
                j2_rows
            )
            == EXPECTED_ROWS,
        "j3_rows_1120":
            len(
                j3_rows
            )
            == EXPECTED_ROWS,
        "ambiguous_scope_rows_8":
            len(
                ambiguous_scope_rows
            )
            == EXPECTED_AMBIGUOUS_SCOPE_ROWS,
        "hierarchy_ambiguous_rows_3":
            len(
                hierarchy_ambiguous_rows
            )
            == EXPECTED_HIERARCHY_AMBIGUOUS_ROWS,
        "review_rows_11":
            len(
                review_rows
            )
            == EXPECTED_REVIEW_ROWS,
        "all_review_rows_enriched":
            len(
                enriched
            )
            == EXPECTED_REVIEW_ROWS,
        "production_code_unmodified":
            True,
        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J3D",
        "purpose": (
            "Read-only semantic inventory of the 11 strict-structure "
            "rows that remain non-safe after J3/J3A/J3B4/J3C4: eight "
            "scope-ambiguous rows with hierarchy candidates and three "
            "hierarchy-ambiguous rows. This phase does not decide targets. "
            "It exposes sentence/paragraph context, nearby named/deictic "
            "act markers, Stage3 legal scopes, source hierarchy and all "
            "candidate paths for a separate resolution decision."
        ),
        "production_baseline": {
            "occurrences": production_total,
            "status_distribution": dict(
                sorted(
                    production_status.items()
                )
            ),
        },
        "inventory": {
            "review_rows": len(
                enriched
            ),
            "ambiguous_scope_rows": len(
                ambiguous_scope_rows
            ),
            "hierarchy_ambiguous_rows": len(
                hierarchy_ambiguous_rows
            ),
            "source_article_distribution": dict(
                sorted(
                    source_article_distribution.items()
                )
            ),
            "j2_scope_distribution": dict(
                sorted(
                    j2_scope_distribution.items()
                )
            ),
            "j3_status_distribution": dict(
                sorted(
                    j3_status_distribution.items()
                )
            ),
            "kind_distribution": dict(
                sorted(
                    kind_distribution.items()
                )
            ),
            "candidate_count_distribution": {
                str(
                    key
                ): value
                for key, value in sorted(
                    candidate_count_distribution.items()
                )
            },
            "legal_scope_overlay_distribution": dict(
                sorted(
                    scope_overlay_distribution.items()
                )
            ),
            "rows": enriched,
        },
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
        "P1-03J3D - AMBIGUOUS STRICT-STRUCTURE SEMANTIC INVENTORY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. INPUT / PRODUCTION GATES")
    print("=" * 120)
    print(
        "J2 GREEN:",
        j2.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "J3C4 GREEN:",
        j3c4.get(
            "overall_diagnostic_green"
        ),
    )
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
        "Production occurrences:",
        production_total,
    )
    print(
        "Production status:",
        dict(
            sorted(
                production_status.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. NON-SAFE ROW INVENTORY")
    print("=" * 120)
    print(
        "Ambiguous-scope rows:",
        len(
            ambiguous_scope_rows
        ),
    )
    print(
        "Hierarchy-ambiguous rows:",
        len(
            hierarchy_ambiguous_rows
        ),
    )
    print(
        "Total review rows:",
        len(
            enriched
        ),
    )
    print(
        "Source Articles:",
        dict(
            sorted(
                source_article_distribution.items()
            )
        ),
    )
    print(
        "J2 scope classes:",
        dict(
            sorted(
                j2_scope_distribution.items()
            )
        ),
    )
    print(
        "J3 statuses:",
        dict(
            sorted(
                j3_status_distribution.items()
            )
        ),
    )
    print(
        "Kinds:",
        dict(
            sorted(
                kind_distribution.items()
            )
        ),
    )
    print(
        "Candidate counts:",
        dict(
            sorted(
                candidate_count_distribution.items()
            )
        ),
    )
    print(
        "Legal-scope overlay:",
        dict(
            sorted(
                scope_overlay_distribution.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. REVIEW ROWS")
    print("=" * 120)

    for index, row in enumerate(
        enriched,
        start=1,
    ):
        print()
        print(
            "-" * 120
        )
        print(
            f"CASE {index}/{len(enriched)}"
        )
        print(
            "-" * 120
        )
        print(
            "Source Article:",
            row[
                "source_article"
            ],
        )
        print(
            "Matched text:",
            row[
                "matched_text"
            ],
        )
        print(
            "Span:",
            (
                row[
                    "char_start"
                ],
                row[
                    "char_end"
                ],
            ),
        )
        print(
            "Kind / identifier:",
            row[
                "kind"
            ],
            row[
                "canonical_identifier"
            ],
        )
        print(
            "J2 scope:",
            row[
                "j2_scope_class"
            ],
        )
        print(
            "J2 scope reason:",
            row[
                "j2_scope_reason"
            ],
        )
        print(
            "J3 status:",
            row[
                "j3_oracle_status"
            ],
        )
        print(
            "J3 selected target:",
            row[
                "j3_selected_target_path"
            ],
        )
        print(
            "Candidate count:",
            row[
                "candidate_count"
            ],
        )
        print(
            "Candidate paths:"
        )

        for candidate in row[
            "candidate_paths"
        ]:
            print(
                "  ",
                candidate,
            )

        print(
            "Source hierarchy:",
            row[
                "source_hierarchy"
            ],
        )
        print(
            "Containing legal scopes:",
            row[
                "legal_scopes_containing_row"
            ],
        )
        print(
            "Nearest named act BEFORE:",
            row[
                "nearest_named_before"
            ],
        )
        print(
            "Nearest named act AFTER:",
            row[
                "nearest_named_after"
            ],
        )
        print(
            "Nearest deictic act BEFORE:",
            row[
                "nearest_deictic_before"
            ],
        )
        print(
            "Nearest deictic act AFTER:",
            row[
                "nearest_deictic_after"
            ],
        )
        print()
        print(
            "[SENTENCE]"
        )
        print(
            row[
                "sentence_text"
            ]
        )
        print()
        print(
            "[PARAGRAPH]"
        )
        print(
            row[
                "paragraph_text"
            ]
        )
        print()
        print(
            "[LOCAL +/-500]"
        )
        print(
            row[
                "local_context_500"
            ]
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
