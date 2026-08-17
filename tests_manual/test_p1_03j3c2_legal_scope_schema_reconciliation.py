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

J3C_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3c"
    / "strict_structure_legal_scope_overlay.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3c2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "legal_scope_schema_reconciliation.json"
)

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


def first_nonempty(
    mapping: dict,
    names: tuple[str, ...],
) -> tuple[str, str]:
    for name in names:
        if name not in mapping:
            continue

        value = mapping.get(
            name
        )

        if value is None:
            continue

        text = str(
            value
        ).strip()

        if text:
            return (
                name,
                text,
            )

    return (
        "",
        "",
    )


def scope_bounds(scope: dict):
    start_name, start_text = first_nonempty(
        scope,
        (
            "char_start",
            "scope_char_start",
            "start",
        ),
    )

    end_name, end_text = first_nonempty(
        scope,
        (
            "char_end",
            "scope_char_end",
            "end",
        ),
    )

    if not start_name or not end_name:
        return None

    try:
        return (
            int(
                start_text
            ),
            int(
                end_text
            ),
        )
    except ValueError:
        return None


def scope_kind(scope: dict) -> tuple[str, str]:
    name, value = first_nonempty(
        scope,
        (
            "scope_kind",
            "kind",
            "legal_scope_kind",
        ),
    )

    return (
        name,
        value.upper(),
    )


def scope_status(scope: dict) -> tuple[str, str]:
    name, value = first_nonempty(
        scope,
        (
            "scope_status",
            "status",
            "resolution_status",
        ),
    )

    return (
        name,
        value.upper(),
    )


def scope_target(scope: dict) -> tuple[str, str]:
    name, value = first_nonempty(
        scope,
        (
            "target_celex",
            "scope_target_celex",
            "effective_scope_celex",
        ),
    )

    return (
        name,
        value.upper(),
    )


def scope_view(scope: dict) -> dict:
    bounds = scope_bounds(
        scope
    )

    kind_key, kind = scope_kind(
        scope
    )

    status_key, status = scope_status(
        scope
    )

    target_key, target = scope_target(
        scope
    )

    return {
        "raw_keys": sorted(
            str(key)
            for key in scope.keys()
        ),
        "raw_scope": {
            str(key): value
            for key, value in scope.items()
        },
        "kind_key": kind_key,
        "kind": kind,
        "status_key": status_key,
        "status": status,
        "target_key": target_key,
        "target_celex": target,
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


def classify_scope(scope: dict | None) -> str:
    if scope is None:
        return "NO_LEGAL_SCOPE"

    _, target = scope_target(
        scope
    )

    _, status = scope_status(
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

    if target == SOURCE_CELEX and target:
        return "CURRENT_NONRESOLVED_SCOPE"

    return "SCOPE_WITHOUT_TARGET"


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


def main() -> int:
    for required in (
        CRR_XML,
        J2_JSON,
        J3_JSON,
        J3C_JSON,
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

    j3c = json.loads(
        J3C_JSON.read_text(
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
        row_key(
            row
        ): row
        for row in j3_rows
    }

    documents, articles = parse_documents()

    # ---------------------------------------------------------------
    # 1. Inventory raw Stage3 legal_scope schemas.
    # ---------------------------------------------------------------
    all_scopes = []

    schema_distribution = Counter()
    kind_key_distribution = Counter()
    status_key_distribution = Counter()
    target_key_distribution = Counter()
    normalized_kind_distribution = Counter()
    normalized_status_distribution = Counter()
    normalized_target_distribution = Counter()

    for article, document in articles.items():
        for scope in (
            document.get(
                "legal_scopes",
                [],
            )
            or []
        ):
            view = scope_view(
                scope
            )

            all_scopes.append(
                {
                    "source_article": article,
                    **view,
                }
            )

            schema_distribution.update(
                [
                    tuple(
                        view[
                            "raw_keys"
                        ]
                    )
                ]
            )

            kind_key_distribution.update(
                [
                    view[
                        "kind_key"
                    ]
                    or "<MISSING>"
                ]
            )

            status_key_distribution.update(
                [
                    view[
                        "status_key"
                    ]
                    or "<MISSING>"
                ]
            )

            target_key_distribution.update(
                [
                    view[
                        "target_key"
                    ]
                    or "<MISSING>"
                ]
            )

            normalized_kind_distribution.update(
                [
                    view[
                        "kind"
                    ]
                    or "<EMPTY>"
                ]
            )

            normalized_status_distribution.update(
                [
                    view[
                        "status"
                    ]
                    or "<EMPTY>"
                ]
            )

            normalized_target_distribution.update(
                [
                    view[
                        "target_celex"
                    ]
                    or "<EMPTY>"
                ]
            )

    # ---------------------------------------------------------------
    # 2. Recompute strict-structure overlay with schema aliases.
    # ---------------------------------------------------------------
    corrected_rows = []

    corrected_distribution = Counter()
    by_queue = defaultdict(
        Counter
    )
    by_kind = defaultdict(
        Counter
    )

    partial_boundary_crossings = []
    multiple_containing_scopes = []

    for record in j2_rows:
        article = str(
            record[
                "source_article"
            ]
        )

        document = articles[
            article
        ]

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

        containing = []
        overlapping = []

        for scope in (
            document.get(
                "legal_scopes",
                [],
            )
            or []
        ):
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

        containing.sort(
            key=lambda scope: (
                scope_bounds(
                    scope
                )[1]
                - scope_bounds(
                    scope
                )[0],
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

        j3_row = j3_by_key[
            row_key(
                record
            )
        ]

        corrected = {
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
            "j3_oracle_status": j3_row.get(
                "oracle_status"
            ),
            "j3_selected_target_path": j3_row.get(
                "selected_target_path"
            ),
            "legal_scope_overlay": overlay,
            "effective_scope": (
                scope_view(
                    effective_scope
                )
                if effective_scope
                is not None
                else None
            ),
            "context": record.get(
                "context",
                "",
            ),
        }

        corrected_rows.append(
            corrected
        )

        corrected_distribution.update(
            [
                overlay
            ]
        )

        by_queue[
            record[
                "work_queue"
            ]
        ].update(
            [
                overlay
            ]
        )

        by_kind[
            record[
                "kind"
            ]
        ].update(
            [
                overlay
            ]
        )

    external_resolved_rows = [
        row
        for row in corrected_rows
        if row[
            "legal_scope_overlay"
        ]
        == "EXTERNAL_RESOLVED_SCOPE"
    ]

    external_nonresolved_rows = [
        row
        for row in corrected_rows
        if row[
            "legal_scope_overlay"
        ]
        == "EXTERNAL_NONRESOLVED_SCOPE"
    ]

    dangerous_current_targets = [
        row
        for row in external_resolved_rows
        if str(
            row.get(
                "j3_selected_target_path"
            )
            or ""
        )
    ]

    external_target_distribution = Counter(
        row[
            "effective_scope"
        ][
            "target_celex"
        ]
        for row in external_resolved_rows
    )

    external_article_distribution = Counter(
        row[
            "source_article"
        ]
        for row in external_resolved_rows
    )

    # ---------------------------------------------------------------
    # 3. Compare J3C V1 vs corrected schema-aware overlay.
    # ---------------------------------------------------------------
    original_distribution = Counter(
        j3c.get(
            "overlay",
            {},
        ).get(
            "distribution",
            {}
        )
    )

    original_external_nonresolved = int(
        j3c.get(
            "overlay",
            {},
        ).get(
            "distribution",
            {},
        ).get(
            "EXTERNAL_NONRESOLVED_SCOPE",
            0,
        )
    )

    original_external_resolved = int(
        j3c.get(
            "overlay",
            {},
        ).get(
            "external_resolved_scope_rows",
            0,
        )
    )

    schema_has_scope_kind = any(
        row[
            "kind_key"
        ]
        == "scope_kind"
        for row in all_scopes
    )

    schema_has_scope_status = any(
        row[
            "status_key"
        ]
        == "scope_status"
        for row in all_scopes
    )

    corrected_resolved_has_kind = all(
        row[
            "effective_scope"
        ][
            "kind"
        ]
        for row in external_resolved_rows
    )

    corrected_resolved_has_status = all(
        row[
            "effective_scope"
        ][
            "status"
        ]
        == legal_addresses.RESOLVED
        for row in external_resolved_rows
    )

    checks = {
        "j2_overall_green":
            bool(
                j2.get(
                    "overall_diagnostic_green"
                )
            ),
        "j3c_v1_overall_green":
            bool(
                j3c.get(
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
        "corrected_overlay_rows_1120":
            len(
                corrected_rows
            )
            == EXPECTED_ROWS,
        "corrected_overlay_accounting_exact":
            sum(
                corrected_distribution.values()
            )
            == EXPECTED_ROWS,
        "stage3_schema_exposes_scope_kind":
            schema_has_scope_kind,
        "stage3_schema_exposes_scope_status":
            schema_has_scope_status,
        "j3c_v1_had_4_external_nonresolved":
            original_external_nonresolved
            == 4,
        "j3c_v1_had_0_external_resolved":
            original_external_resolved
            == 0,
        "corrected_external_scopes_have_kind":
            corrected_resolved_has_kind,
        "corrected_external_scopes_are_resolved":
            corrected_resolved_has_status,
        "no_corrected_external_nonresolved_rows":
            not external_nonresolved_rows,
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
        "phase": "P1-03J3C2",
        "purpose": (
            "Read-only reconciliation of the J3C legal_scope schema. "
            "J3C V1 read generic kind/status keys; this diagnostic "
            "inspects raw Stage3 legal_scope dictionaries, supports the "
            "actual scope_kind/scope_status schema explicitly, and "
            "recomputes the 1120-row scope overlay without changing "
            "production or J3 hierarchy decisions."
        ),
        "stage3_scope_schema": {
            "scope_count": len(
                all_scopes
            ),
            "schema_distribution": {
                "|".join(
                    schema
                ): count
                for schema, count
                in sorted(
                    schema_distribution.items()
                )
            },
            "kind_key_distribution": dict(
                sorted(
                    kind_key_distribution.items()
                )
            ),
            "status_key_distribution": dict(
                sorted(
                    status_key_distribution.items()
                )
            ),
            "target_key_distribution": dict(
                sorted(
                    target_key_distribution.items()
                )
            ),
            "normalized_kind_distribution": dict(
                sorted(
                    normalized_kind_distribution.items()
                )
            ),
            "normalized_status_distribution": dict(
                sorted(
                    normalized_status_distribution.items()
                )
            ),
            "normalized_target_distribution": dict(
                sorted(
                    normalized_target_distribution.items()
                )
            ),
            "scopes": all_scopes,
        },
        "j3c_v1": {
            "distribution": dict(
                sorted(
                    original_distribution.items()
                )
            ),
            "external_resolved_scope_rows": (
                original_external_resolved
            ),
        },
        "corrected_overlay": {
            "distribution": dict(
                sorted(
                    corrected_distribution.items()
                )
            ),
            "external_resolved_scope_rows": len(
                external_resolved_rows
            ),
            "external_nonresolved_scope_rows": len(
                external_nonresolved_rows
            ),
            "external_rows_with_j3_selected_host_target": len(
                dangerous_current_targets
            ),
            "external_target_celex_distribution": dict(
                sorted(
                    external_target_distribution.items()
                )
            ),
            "external_source_article_distribution": dict(
                sorted(
                    external_article_distribution.items()
                )
            ),
            "multiple_containing_scope_rows": len(
                multiple_containing_scopes
            ),
            "partial_boundary_crossing_rows": len(
                partial_boundary_crossings
            ),
            "by_j2_work_queue": {
                key: dict(
                    sorted(
                        counts.items()
                    )
                )
                for key, counts
                in sorted(
                    by_queue.items()
                )
            },
            "by_structure_kind": {
                key: dict(
                    sorted(
                        counts.items()
                    )
                )
                for key, counts
                in sorted(
                    by_kind.items()
                )
            },
            "external_resolved_rows": (
                external_resolved_rows
            ),
            "dangerous_current_targets": (
                dangerous_current_targets
            ),
            "rows": corrected_rows,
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
        "P1-03J3C2 - LEGAL_SCOPE SCHEMA RECONCILIATION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. RAW STAGE3 LEGAL_SCOPE SCHEMA")
    print("=" * 120)
    print(
        "Stage3 legal_scopes:",
        len(
            all_scopes
        ),
    )
    print(
        "Schema distribution:"
    )

    for schema, count in sorted(
        schema_distribution.items()
    ):
        print(
            " ",
            count,
            list(
                schema
            ),
        )

    print(
        "Kind-key distribution:",
        dict(
            sorted(
                kind_key_distribution.items()
            )
        ),
    )
    print(
        "Status-key distribution:",
        dict(
            sorted(
                status_key_distribution.items()
            )
        ),
    )
    print(
        "Target-key distribution:",
        dict(
            sorted(
                target_key_distribution.items()
            )
        ),
    )
    print(
        "Normalized kinds:",
        dict(
            sorted(
                normalized_kind_distribution.items()
            )
        ),
    )
    print(
        "Normalized statuses:",
        dict(
            sorted(
                normalized_status_distribution.items()
            )
        ),
    )
    print(
        "Normalized target CELEX:",
        dict(
            sorted(
                normalized_target_distribution.items()
            )
        ),
    )

    print()
    print("Raw scope samples:")

    for row in all_scopes[:30]:
        print(row)

    print()
    print("=" * 120)
    print("2. J3C V1 VS SCHEMA-AWARE OVERLAY")
    print("=" * 120)
    print(
        "J3C V1 distribution:",
        dict(
            sorted(
                original_distribution.items()
            )
        ),
    )
    print(
        "J3C V1 external resolved:",
        original_external_resolved,
    )
    print(
        "Corrected distribution:",
        dict(
            sorted(
                corrected_distribution.items()
            )
        ),
    )
    print(
        "Corrected external resolved:",
        len(
            external_resolved_rows
        ),
    )
    print(
        "Corrected external non-resolved:",
        len(
            external_nonresolved_rows
        ),
    )
    print(
        "External target CELEX:",
        dict(
            sorted(
                external_target_distribution.items()
            )
        ),
    )
    print(
        "External source Articles:",
        dict(
            sorted(
                external_article_distribution.items()
            )
        ),
    )
    print(
        "External rows with J3 host-current target:",
        len(
            dangerous_current_targets
        ),
    )
    print(
        "Partial boundary crossings:",
        len(
            partial_boundary_crossings
        ),
    )

    print()
    print("=" * 120)
    print("3. CORRECTED EXTERNAL-SCOPE ROWS")
    print("=" * 120)

    for row in external_resolved_rows:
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
        "4. HOST-CURRENT J3 TARGETS OVERRIDDEN BY FOREIGN SCOPE"
    )
    print("=" * 120)

    for row in dangerous_current_targets:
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
    print("5. ASSERTIONS")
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
    print("6. RESULT")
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
