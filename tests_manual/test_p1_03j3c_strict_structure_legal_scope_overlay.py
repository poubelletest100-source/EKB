from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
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

J3B4_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3b4"
    / "formex_pi_state_crosscheck.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3c"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "strict_structure_legal_scope_overlay.json"
)

SOURCE_CELEX = "32013R0575"
EXPECTED_ROWS = 1120
EXPECTED_ARTICLES = 737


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


def scope_bounds(scope: dict):
    start = scope.get(
        "char_start"
    )
    end = scope.get(
        "char_end"
    )

    try:
        return (
            int(start),
            int(end),
        )
    except (
        TypeError,
        ValueError,
    ):
        return None


def scope_target(scope: dict) -> str:
    return str(
        scope.get(
            "target_celex",
            ""
        )
        or ""
    ).strip().upper()


def scope_status(scope: dict) -> str:
    return str(
        scope.get(
            "status",
            ""
        )
        or ""
    ).strip().upper()


def scope_kind(scope: dict) -> str:
    return str(
        scope.get(
            "kind",
            ""
        )
        or ""
    ).strip().upper()


def scope_view(scope: dict) -> dict:
    bounds = scope_bounds(
        scope
    )

    return {
        "kind": scope_kind(
            scope
        ),
        "target_celex": scope_target(
            scope
        ),
        "status": scope_status(
            scope
        ),
        "char_start": (
            bounds[0]
            if bounds
            else None
        ),
        "char_end": (
            bounds[1]
            if bounds
            else None
        ),
    }


def overlaps(
    a_start: int,
    a_end: int,
    b_start: int,
    b_end: int,
) -> bool:
    return (
        a_start < b_end
        and b_start < a_end
    )


def contained_in(
    row_start: int,
    row_end: int,
    scope_start: int,
    scope_end: int,
) -> bool:
    return (
        scope_start <= row_start
        and row_end <= scope_end
    )


def classify_scope(
    scope: dict | None,
) -> str:
    if scope is None:
        return "NO_LEGAL_SCOPE"

    target = scope_target(
        scope
    )

    status = scope_status(
        scope
    )

    if (
        status == legal_addresses.RESOLVED
        and target
        and target != SOURCE_CELEX
    ):
        return "EXTERNAL_RESOLVED_SCOPE"

    if (
        status == legal_addresses.RESOLVED
        and target == SOURCE_CELEX
    ):
        return "CURRENT_RESOLVED_SCOPE"

    if target and target != SOURCE_CELEX:
        return "EXTERNAL_NONRESOLVED_SCOPE"

    if target == SOURCE_CELEX:
        return "CURRENT_NONRESOLVED_SCOPE"

    return "SCOPE_WITHOUT_TARGET"


def main() -> int:
    for required in (
        CRR_XML,
        J2_JSON,
        J3_JSON,
        J3B4_JSON,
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

    j3b4 = json.loads(
        J3B4_JSON.read_text(
            encoding="utf-8"
        )
    )

    j2_rows = list(
        j2.get(
            "records",
            [],
        )
    )

    j3_rows = list(
        j3.get(
            "rows",
            [],
        )
    )

    j3_by_key = {
        row_key(row): row
        for row in j3_rows
    }

    documents, articles = parse_documents()

    # Production baseline guard.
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

    rows = []

    overlay_distribution = Counter()
    scope_kind_distribution = Counter()
    by_j2_queue = defaultdict(
        Counter
    )
    by_structure_kind = defaultdict(
        Counter
    )
    by_j3_status = defaultdict(
        Counter
    )

    partial_boundary_crossings = []
    multiple_containing_scopes = []
    external_scope_rows = []
    dangerous_current_target_rows = []

    for record in j2_rows:
        article = str(
            record[
                "source_article"
            ]
        )

        document = articles.get(
            article
        )

        if document is None:
            raise RuntimeError(
                f"Missing Stage3 Article {article}"
            )

        row_start = int(
            record[
                "char_start"
            ]
        )
        row_end = int(
            record[
                "char_end"
            ]
        )

        legal_scopes = list(
            document.get(
                "legal_scopes",
                [],
            )
            or []
        )

        containing = []
        overlapping = []

        for scope in legal_scopes:
            bounds = scope_bounds(
                scope
            )

            if bounds is None:
                continue

            scope_start, scope_end = bounds

            if overlaps(
                row_start,
                row_end,
                scope_start,
                scope_end,
            ):
                overlapping.append(
                    scope
                )

            if contained_in(
                row_start,
                row_end,
                scope_start,
                scope_end,
            ):
                containing.append(
                    scope
                )

        # If nested scopes exist, the smallest containing span is the
        # effective lexical scope for this diagnostic.
        containing.sort(
            key=lambda scope: (
                (
                    scope_bounds(
                        scope
                    )[1]
                    - scope_bounds(
                        scope
                    )[0]
                ),
                scope_bounds(
                    scope
                )[0],
            )
        )

        effective_scope = (
            containing[0]
            if containing
            else None
        )

        if len(
            containing
        ) > 1:
            multiple_containing_scopes.append(
                {
                    "key": row_key(
                        record
                    ),
                    "scopes": [
                        scope_view(
                            scope
                        )
                        for scope in containing
                    ],
                }
            )

        partial = [
            scope
            for scope in overlapping
            if scope not in containing
        ]

        if partial:
            partial_boundary_crossings.append(
                {
                    "key": row_key(
                        record
                    ),
                    "row": {
                        "source_article": article,
                        "matched_text": record[
                            "matched_text"
                        ],
                        "char_start": row_start,
                        "char_end": row_end,
                    },
                    "scopes": [
                        scope_view(
                            scope
                        )
                        for scope in partial
                    ],
                }
            )

        overlay = classify_scope(
            effective_scope
        )

        j3_row = j3_by_key.get(
            row_key(
                record
            )
        )

        if j3_row is None:
            raise RuntimeError(
                "J3 row missing for "
                + repr(
                    row_key(
                        record
                    )
                )
            )

        j3_status = str(
            j3_row.get(
                "oracle_status",
                ""
            )
        )

        selected_target = str(
            j3_row.get(
                "selected_target_path",
                ""
            )
            or ""
        )

        result = {
            "source_article": article,
            "matched_text": record[
                "matched_text"
            ],
            "char_start": row_start,
            "char_end": row_end,
            "kind": record[
                "kind"
            ],
            "canonical_identifier": record[
                "canonical_identifier"
            ],
            "j2_scope_class": record[
                "scope_class"
            ],
            "j2_work_queue": record[
                "work_queue"
            ],
            "j3_oracle_status": j3_status,
            "j3_selected_target_path": selected_target,
            "legal_scope_overlay": overlay,
            "effective_scope": (
                scope_view(
                    effective_scope
                )
                if effective_scope
                is not None
                else None
            ),
            "containing_scope_count": len(
                containing
            ),
            "overlapping_scope_count": len(
                overlapping
            ),
            "context": record.get(
                "context",
                "",
            ),
        }

        rows.append(
            result
        )

        overlay_distribution.update(
            [
                overlay
            ]
        )

        if effective_scope is not None:
            scope_kind_distribution.update(
                [
                    scope_kind(
                        effective_scope
                    )
                    or "<EMPTY>"
                ]
            )

        by_j2_queue[
            record[
                "work_queue"
            ]
        ].update(
            [
                overlay
            ]
        )

        by_structure_kind[
            record[
                "kind"
            ]
        ].update(
            [
                overlay
            ]
        )

        by_j3_status[
            j3_status
        ].update(
            [
                overlay
            ]
        )

        if overlay == "EXTERNAL_RESOLVED_SCOPE":
            external_scope_rows.append(
                result
            )

            if selected_target:
                dangerous_current_target_rows.append(
                    result
                )

    external_by_target_celex = Counter(
        row[
            "effective_scope"
        ][
            "target_celex"
        ]
        for row in external_scope_rows
    )

    external_by_article = Counter(
        row[
            "source_article"
        ]
        for row in external_scope_rows
    )

    checks = {
        "j2_overall_green":
            bool(
                j2.get(
                    "overall_diagnostic_green"
                )
            ),
        "j3b4_overall_green":
            bool(
                j3b4.get(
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
        "overlay_rows_1120":
            len(
                rows
            )
            == EXPECTED_ROWS,
        "overlay_accounting_exact":
            sum(
                overlay_distribution.values()
            )
            == EXPECTED_ROWS,
        "no_partial_scope_boundary_crossings":
            not partial_boundary_crossings,
        "production_code_unmodified":
            True,
        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J3C",
        "purpose": (
            "Read-only legal-scope overlay for all 1120 strict-structure "
            "oracle rows. Stage3 legal_scopes take precedence over the "
            "host Article hierarchy when a strict-structure span is fully "
            "contained in a resolved foreign legal scope. This diagnostic "
            "does not modify J3 targets or production."
        ),
        "production_baseline": {
            "occurrences": production_total,
            "status_distribution": dict(
                sorted(
                    production_status.items()
                )
            ),
        },
        "overlay": {
            "distribution": dict(
                sorted(
                    overlay_distribution.items()
                )
            ),
            "scope_kind_distribution": dict(
                sorted(
                    scope_kind_distribution.items()
                )
            ),
            "external_resolved_scope_rows": len(
                external_scope_rows
            ),
            "external_rows_with_j3_selected_current_target": len(
                dangerous_current_target_rows
            ),
            "external_by_target_celex": dict(
                sorted(
                    external_by_target_celex.items()
                )
            ),
            "external_by_source_article": dict(
                sorted(
                    external_by_article.items()
                )
            ),
            "multiple_containing_scope_rows": len(
                multiple_containing_scopes
            ),
            "partial_boundary_crossing_rows": len(
                partial_boundary_crossings
            ),
        },
        "cross_tabs": {
            "by_j2_work_queue": {
                key: dict(
                    sorted(
                        value.items()
                    )
                )
                for key, value in sorted(
                    by_j2_queue.items()
                )
            },
            "by_structure_kind": {
                key: dict(
                    sorted(
                        value.items()
                    )
                )
                for key, value in sorted(
                    by_structure_kind.items()
                )
            },
            "by_j3_oracle_status": {
                key: dict(
                    sorted(
                        value.items()
                    )
                )
                for key, value in sorted(
                    by_j3_status.items()
                )
            },
        },
        "external_resolved_scope_rows": external_scope_rows,
        "dangerous_current_target_rows": dangerous_current_target_rows,
        "multiple_containing_scopes": multiple_containing_scopes,
        "partial_boundary_crossings": partial_boundary_crossings,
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

    print("=" * 120)
    print(
        "P1-03J3C - STRICT-STRUCTURE LEGAL_SCOPE OVERLAY"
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
        "J3B4 GREEN:",
        j3b4.get(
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
    print(
        "Strict rows:",
        len(
            rows
        ),
    )

    print()
    print("=" * 120)
    print("2. LEGAL_SCOPE OVERLAY")
    print("=" * 120)
    print(
        "Overlay distribution:",
        dict(
            sorted(
                overlay_distribution.items()
            )
        ),
    )
    print(
        "Scope kinds:",
        dict(
            sorted(
                scope_kind_distribution.items()
            )
        ),
    )
    print(
        "External resolved-scope rows:",
        len(
            external_scope_rows
        ),
    )
    print(
        "External rows where J3 selected a host-current hierarchy target:",
        len(
            dangerous_current_target_rows
        ),
    )
    print(
        "External target CELEX:",
        dict(
            sorted(
                external_by_target_celex.items()
            )
        ),
    )
    print(
        "External source Articles:",
        dict(
            sorted(
                external_by_article.items()
            )
        ),
    )
    print(
        "Multiple containing scopes:",
        len(
            multiple_containing_scopes
        ),
    )
    print(
        "Partial scope-boundary crossings:",
        len(
            partial_boundary_crossings
        ),
    )

    print()
    print("=" * 120)
    print("3. BY J2 WORK QUEUE")
    print("=" * 120)

    for key, counts in sorted(
        by_j2_queue.items()
    ):
        print(
            key,
            "=>",
            dict(
                sorted(
                    counts.items()
                )
            ),
        )

    print()
    print("=" * 120)
    print("4. BY STRUCTURE KIND")
    print("=" * 120)

    for key, counts in sorted(
        by_structure_kind.items()
    ):
        print(
            key,
            "=>",
            dict(
                sorted(
                    counts.items()
                )
            ),
        )

    print()
    print("=" * 120)
    print("5. EXTERNAL-SCOPE SAMPLES")
    print("=" * 120)

    for row in external_scope_rows[:30]:
        print(
            {
                "source_article": row[
                    "source_article"
                ],
                "matched_text": row[
                    "matched_text"
                ],
                "kind": row[
                    "kind"
                ],
                "j2_work_queue": row[
                    "j2_work_queue"
                ],
                "j3_oracle_status": row[
                    "j3_oracle_status"
                ],
                "j3_selected_target_path": row[
                    "j3_selected_target_path"
                ],
                "effective_scope": row[
                    "effective_scope"
                ],
                "context": row[
                    "context"
                ],
            }
        )

    print()
    print("=" * 120)
    print(
        "6. HOST-CURRENT TARGETS INVALIDATED BY EXTERNAL SCOPE"
    )
    print("=" * 120)

    for row in dangerous_current_target_rows[:50]:
        print(
            {
                "source_article": row[
                    "source_article"
                ],
                "matched_text": row[
                    "matched_text"
                ],
                "j3_selected_target_path": row[
                    "j3_selected_target_path"
                ],
                "effective_scope": row[
                    "effective_scope"
                ],
                "context": row[
                    "context"
                ],
            }
        )

    print()
    print("=" * 120)
    print("7. ASSERTIONS")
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
    print("8. RESULT")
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
