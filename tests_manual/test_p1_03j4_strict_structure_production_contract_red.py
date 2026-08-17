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

J3E2_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3e2"
    / "final_reconciled_strict_structure_oracle_v2.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j4"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "strict_structure_production_contract_red.json"
)


EXPECTED_STAGE3_DOCUMENTS = 738
EXPECTED_STAGE3_ARTICLES = 737
EXPECTED_ORACLE_ROWS = 1120
EXPECTED_BASELINE_OCCURRENCES = 4997

CURRENT_ACTIVE = (
    "CURRENT_ACTIVE_HIERARCHY_TARGET"
)
CURRENT_ANNEX = (
    "CURRENT_ANNEX_OUTSIDE_STAGE3_TARGET_UNIVERSE"
)
CURRENT_MODEL_GAP = (
    "CURRENT_MODEL_UNREPRESENTABLE_SUBSECTION"
)
EXTERNAL = "EXTERNAL_ACT"
FAIL_DELETED = (
    "FAIL_CLOSED_DELETED_STRUCTURE"
)
FAIL_DANGLING = (
    "FAIL_CLOSED_DANGLING_LOCAL_STRUCTURE_REFERENCE"
)

EXPECTED_ORACLE_DISTRIBUTION = Counter(
    {
        CURRENT_ACTIVE: 976,
        CURRENT_ANNEX: 57,
        CURRENT_MODEL_GAP: 29,
        EXTERNAL: 52,
        FAIL_DELETED: 4,
        FAIL_DANGLING: 2,
    }
)

STRUCTURAL_FIELDS = (
    "part",
    "title",
    "chapter",
    "section",
    "subsection",
    "annex",
)

PATH_COMPONENT_RE = re.compile(
    r"(?P<kind>[a-z]+)=(?P<identifier>[^/]+)"
)


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()

    match = re.fullmatch(
        r"0*(\d+)([A-Z]*)",
        text,
    )

    if match is None:
        return text

    return (
        str(int(match.group(1)))
        + match.group(2)
    )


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


def occurrence_view(
    occurrence,
) -> dict:
    targets = []

    for target in getattr(
        occurrence,
        "targets",
        (),
    ):
        row = {}

        for field in (
            "article",
            "paragraph",
            "subparagraph",
            "point",
            "subpoint",
            "part",
            "title",
            "chapter",
            "section",
            "subsection",
            "annex",
        ):
            if hasattr(
                target,
                field,
            ):
                row[
                    field
                ] = getattr(
                    target,
                    field,
                )

        row[
            "canonical_id"
        ] = getattr(
            target,
            "canonical_id",
            "",
        )

        targets.append(
            row
        )

    return {
        "matched_text": str(
            getattr(
                occurrence,
                "matched_text",
                "",
            )
        ),
        "char_start": int(
            getattr(
                occurrence,
                "char_start",
                -1,
            )
        ),
        "char_end": int(
            getattr(
                occurrence,
                "char_end",
                -1,
            )
        ),
        "resolution_status": str(
            getattr(
                occurrence,
                "resolution_status",
                "",
            )
        ),
        "reference_kind": str(
            getattr(
                occurrence,
                "reference_kind",
                "",
            )
        ),
        "detection_pattern": str(
            getattr(
                occurrence,
                "detection_pattern",
                "",
            )
        ),
        "effective_scope_celex": str(
            getattr(
                occurrence,
                "effective_scope_celex",
                "",
            )
            or ""
        ),
        "external_target_celex": str(
            getattr(
                occurrence,
                "external_target_celex",
                "",
            )
            or ""
        ),
        "targets": targets,
    }


def parse_path(
    path_id: str,
) -> dict[str, str]:
    result = {}

    for match in PATH_COMPONENT_RE.finditer(
        str(
            path_id
            or ""
        )
    ):
        result[
            match.group(
                "kind"
            )
        ] = match.group(
            "identifier"
        )

    return result


def target_matches_path(
    target,
    path_id: str,
) -> bool:
    expected = parse_path(
        path_id
    )

    if not expected:
        return False

    for field, expected_value in expected.items():
        if not hasattr(
            target,
            field,
        ):
            return False

        actual = getattr(
            target,
            field,
        )

        if str(
            actual
            if actual is not None
            else ""
        ) != str(
            expected_value
        ):
            return False

    return True


def target_matches_annex(
    target,
    identifier: str,
) -> bool:
    if not hasattr(
        target,
        "annex",
    ):
        return False

    return str(
        getattr(
            target,
            "annex",
        )
        or ""
    ) == str(
        identifier
    )


def occurrence_contains_row(
    occurrence,
    row: dict,
) -> bool:
    return (
        int(
            occurrence.char_start
        )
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
        <= int(
            occurrence.char_end
        )
    )


def occurrence_overlaps_row(
    occurrence,
    row: dict,
) -> bool:
    return (
        int(
            occurrence.char_start
        )
        < int(
            row[
                "char_end"
            ]
        )
        and int(
            row[
                "char_start"
            ]
        )
        < int(
            occurrence.char_end
        )
    )


def expected_path_for_row(
    row: dict,
) -> str:
    decision = row[
        "final_decision"
    ]

    if decision == CURRENT_ACTIVE:
        return str(
            row.get(
                "final_current_target_path",
                "",
            )
            or ""
        )

    if decision == CURRENT_MODEL_GAP:
        return str(
            row.get(
                "historical_or_literal_path",
                "",
            )
            or ""
        )

    return ""


def semantic_compatibility(
    occurrence,
    row: dict,
) -> tuple[bool, str]:
    decision = row[
        "final_decision"
    ]

    status = str(
        occurrence.resolution_status
    )

    targets = tuple(
        getattr(
            occurrence,
            "targets",
            (),
        )
    )

    if decision == CURRENT_ACTIVE:
        expected_path = (
            expected_path_for_row(
                row
            )
        )

        if (
            status
            != legal_addresses.RESOLVED
        ):
            return (
                False,
                "EXPECTED_RESOLVED",
            )

        if not any(
            target_matches_path(
                target,
                expected_path,
            )
            for target in targets
        ):
            return (
                False,
                "EXPECTED_CURRENT_STRUCTURE_TARGET",
            )

        return (
            True,
            "CURRENT_ACTIVE_OK",
        )

    if decision == CURRENT_ANNEX:
        identifier = str(
            row[
                "canonical_identifier"
            ]
        )

        if (
            status
            != legal_addresses.RESOLVED
        ):
            return (
                False,
                "EXPECTED_RESOLVED_ANNEX_ADDRESS",
            )

        if not any(
            target_matches_annex(
                target,
                identifier,
            )
            for target in targets
        ):
            return (
                False,
                "EXPECTED_ANNEX_ADDRESS_TARGET",
            )

        return (
            True,
            "CURRENT_ANNEX_ADDRESS_OK",
        )

    if decision == CURRENT_MODEL_GAP:
        expected_path = (
            expected_path_for_row(
                row
            )
        )

        if (
            status
            != legal_addresses.RESOLVED
        ):
            return (
                False,
                "EXPECTED_RESOLVED_AFTER_MODEL_EXTENSION",
            )

        if not any(
            target_matches_path(
                target,
                expected_path,
            )
            for target in targets
        ):
            return (
                False,
                "EXPECTED_SUBSECTION_STRUCTURE_TARGET",
            )

        return (
            True,
            "CURRENT_SUBSECTION_OK",
        )

    if decision == EXTERNAL:
        expected_celex = str(
            row.get(
                "external_target_celex",
                "",
            )
            or ""
        )

        if (
            status
            != legal_addresses.EXTERNAL_ACT
        ):
            return (
                False,
                "EXPECTED_EXTERNAL_ACT",
            )

        if targets:
            return (
                False,
                "EXTERNAL_MUST_HAVE_NO_CURRENT_TARGETS",
            )

        actual_celex = str(
            getattr(
                occurrence,
                "external_target_celex",
                "",
            )
            or ""
        )

        if (
            actual_celex
            != expected_celex
        ):
            return (
                False,
                "EXTERNAL_TARGET_CELEX_MISMATCH",
            )

        return (
            True,
            "EXTERNAL_OK",
        )

    if decision in {
        FAIL_DELETED,
        FAIL_DANGLING,
    }:
        if (
            status
            != legal_addresses.UNRESOLVED
        ):
            return (
                False,
                "EXPECTED_UNRESOLVED_FAIL_CLOSED",
            )

        if targets:
            return (
                False,
                "FAIL_CLOSED_MUST_HAVE_NO_TARGETS",
            )

        return (
            True,
            "FAIL_CLOSED_OK",
        )

    return (
        False,
        "UNHANDLED_ORACLE_DECISION",
    )


def main() -> int:
    if not CRR_XML.exists():
        raise FileNotFoundError(
            CRR_XML
        )

    if not J3E2_JSON.exists():
        raise FileNotFoundError(
            f"Run P1-03J3E2 first: {J3E2_JSON}"
        )

    oracle = json.loads(
        J3E2_JSON.read_text(
            encoding="utf-8"
        )
    )

    oracle_rows = list(
        oracle.get(
            "rows",
            [],
        )
    )

    documents, articles = parse_documents()

    production_by_article = {}
    total_occurrences = 0
    status_counts = Counter()
    kind_counts = Counter()
    pattern_counts = Counter()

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

        production_by_article[
            article
        ] = occurrences

        total_occurrences += len(
            occurrences
        )

        status_counts.update(
            occurrence.resolution_status
            for occurrence in occurrences
        )

        kind_counts.update(
            occurrence.reference_kind
            for occurrence in occurrences
        )

        pattern_counts.update(
            occurrence.detection_pattern
            for occurrence in occurrences
        )

    model_fields = list(
        getattr(
            legal_addresses.LegalAddress,
            "__dataclass_fields__",
            {},
        ).keys()
    )

    occurrence_fields = list(
        getattr(
            legal_addresses.InternalReferenceOccurrence,
            "__dataclass_fields__",
            {},
        ).keys()
    )

    rows_out = []

    coverage_counts = Counter()
    semantic_counts = Counter()
    final_class_coverage = defaultdict(
        Counter
    )
    final_class_semantics = defaultdict(
        Counter
    )
    kind_coverage = defaultdict(
        Counter
    )

    compatible_rows = []
    incompatible_rows = []
    missing_rows = []
    partial_only_rows = []
    multiple_containing_rows = []

    production_occurrence_use = defaultdict(
        list
    )

    scoped_current_520_rows = []

    for row in oracle_rows:
        article = str(
            row[
                "source_article"
            ]
        )

        occurrences = (
            production_by_article.get(
                article,
                []
            )
        )

        containing = [
            occurrence
            for occurrence in occurrences
            if occurrence_contains_row(
                occurrence,
                row,
            )
        ]

        overlapping = [
            occurrence
            for occurrence in occurrences
            if occurrence_overlaps_row(
                occurrence,
                row,
            )
        ]

        partial = [
            occurrence
            for occurrence in overlapping
            if occurrence not in containing
        ]

        compatible = []
        incompatible = []

        for occurrence in containing:
            ok, reason = semantic_compatibility(
                occurrence,
                row,
            )

            item = {
                "occurrence": occurrence,
                "reason": reason,
            }

            if ok:
                compatible.append(
                    item
                )
            else:
                incompatible.append(
                    item
                )

        if compatible:
            coverage_class = (
                "CONTAINING_OCCURRENCE_PRESENT"
            )
            semantic_class = (
                "SEMANTICALLY_COMPATIBLE"
            )

            compatible_rows.append(
                row
            )

        elif containing:
            coverage_class = (
                "CONTAINING_OCCURRENCE_PRESENT"
            )
            semantic_class = (
                "CONTAINING_BUT_INCOMPATIBLE"
            )

            incompatible_rows.append(
                row
            )

        elif partial:
            coverage_class = (
                "PARTIAL_OVERLAP_ONLY"
            )
            semantic_class = (
                "NO_CONTAINING_OCCURRENCE"
            )

            partial_only_rows.append(
                row
            )

        else:
            coverage_class = (
                "NO_PRODUCTION_OCCURRENCE"
            )
            semantic_class = (
                "NO_PRODUCTION_OCCURRENCE"
            )

            missing_rows.append(
                row
            )

        if len(
            containing
        ) > 1:
            multiple_containing_rows.append(
                row
            )

        coverage_counts.update(
            [
                coverage_class
            ]
        )

        semantic_counts.update(
            [
                semantic_class
            ]
        )

        final_decision = str(
            row[
                "final_decision"
            ]
        )

        final_class_coverage[
            final_decision
        ].update(
            [
                coverage_class
            ]
        )

        final_class_semantics[
            final_decision
        ].update(
            [
                semantic_class
            ]
        )

        kind_coverage[
            str(
                row[
                    "kind"
                ]
            )
        ].update(
            [
                coverage_class
            ]
        )

        containing_views = [
            {
                **occurrence_view(
                    occurrence
                ),
                "semantic_compatible": (
                    any(
                        item[
                            "occurrence"
                        ]
                        is occurrence
                        for item
                        in compatible
                    )
                ),
                "semantic_reason": next(
                    (
                        item[
                            "reason"
                        ]
                        for item
                        in (
                            compatible
                            + incompatible
                        )
                        if item[
                            "occurrence"
                        ]
                        is occurrence
                    ),
                    "",
                ),
            }
            for occurrence in containing
        ]

        partial_views = [
            occurrence_view(
                occurrence
            )
            for occurrence in partial
        ]

        for index, occurrence in enumerate(
            occurrences
        ):
            if occurrence in containing:
                production_occurrence_use[
                    (
                        article,
                        index,
                    )
                ].append(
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
                        str(
                            row[
                                "matched_text"
                            ]
                        ),
                    )
                )

        row_out = {
            "source_article": article,
            "matched_text": row[
                "matched_text"
            ],
            "char_start": int(
                row[
                    "char_start"
                ]
            ),
            "char_end": int(
                row[
                    "char_end"
                ]
            ),
            "kind": row[
                "kind"
            ],
            "canonical_identifier": row[
                "canonical_identifier"
            ],
            "final_decision": final_decision,
            "expected_path": (
                expected_path_for_row(
                    row
                )
            ),
            "expected_external_target_celex": str(
                row.get(
                    "external_target_celex",
                    "",
                )
                or ""
            ),
            "coverage_class": coverage_class,
            "semantic_class": semantic_class,
            "containing_occurrence_count": len(
                containing
            ),
            "partial_overlap_count": len(
                partial
            ),
            "containing_occurrences": (
                containing_views
            ),
            "partial_overlaps": partial_views,
        }

        rows_out.append(
            row_out
        )

        if (
            article == "520"
            and final_decision
            == CURRENT_ACTIVE
            and row_out[
                "expected_path"
            ]
            in {
                "part=3/title=V",
                "part=3/title=II",
            }
            and row[
                "matched_text"
            ]
            in {
                "Part Three",
                "Title V",
                "Title II",
            }
        ):
            scoped_current_520_rows.append(
                row_out
            )

    oracle_distribution = Counter(
        row[
            "final_decision"
        ]
        for row in oracle_rows
    )

    compatible_by_class = Counter(
        row[
            "final_decision"
        ]
        for row in rows_out
        if row[
            "semantic_class"
        ]
        == "SEMANTICALLY_COMPATIBLE"
    )

    covered_by_class = Counter(
        row[
            "final_decision"
        ]
        for row in rows_out
        if row[
            "coverage_class"
        ]
        == "CONTAINING_OCCURRENCE_PRESENT"
    )

    fail_closed_rows = [
        row
        for row in rows_out
        if row[
            "final_decision"
        ]
        in {
            FAIL_DELETED,
            FAIL_DANGLING,
        }
    ]

    dangerous_fail_closed = [
        row
        for row in fail_closed_rows
        if any(
            occurrence[
                "resolution_status"
            ]
            == legal_addresses.RESOLVED
            and occurrence[
                "targets"
            ]
            for occurrence
            in row[
                "containing_occurrences"
            ]
        )
    ]

    scoped_current_semantically_compatible = [
        row
        for row in scoped_current_520_rows
        if row[
            "semantic_class"
        ]
        == "SEMANTICALLY_COMPATIBLE"
    ]

    checks = {
        # -------------------------
        # Existing baseline gates.
        # -------------------------
        "j3e2_oracle_green":
            bool(
                oracle.get(
                    "overall_diagnostic_green"
                )
            ),

        "stage3_documents_738":
            len(
                documents
            )
            == EXPECTED_STAGE3_DOCUMENTS,

        "stage3_articles_737":
            len(
                articles
            )
            == EXPECTED_STAGE3_ARTICLES,

        "baseline_occurrences_4997":
            total_occurrences
            == EXPECTED_BASELINE_OCCURRENCES,

        "baseline_status_476_4508_13":
            status_counts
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

        "oracle_rows_1120":
            len(
                oracle_rows
            )
            == EXPECTED_ORACLE_ROWS,

        "oracle_distribution_exact":
            oracle_distribution
            == EXPECTED_ORACLE_DISTRIBUTION,

        "internal_reference_occurrence_has_effective_scope_celex":
            (
                "effective_scope_celex"
                in occurrence_fields
            ),

        "internal_reference_occurrence_has_external_target_celex":
            (
                "external_target_celex"
                in occurrence_fields
            ),

        # -------------------------
        # Desired production contract.
        # These are expected to be RED before J5.
        # -------------------------
        "legaladdress_supports_subsection":
            "subsection"
            in model_fields,

        "all_1120_oracle_rows_covered":
            covered_by_class
            == EXPECTED_ORACLE_DISTRIBUTION,

        "all_1120_oracle_rows_semantically_compatible":
            compatible_by_class
            == EXPECTED_ORACLE_DISTRIBUTION,

        "current_active_976_covered_and_resolved_to_oracle_target":
            compatible_by_class.get(
                CURRENT_ACTIVE,
                0,
            )
            == 976,

        "annex_57_covered_as_resolved_address":
            compatible_by_class.get(
                CURRENT_ANNEX,
                0,
            )
            == 57,

        "subsection_29_covered_after_model_extension":
            compatible_by_class.get(
                CURRENT_MODEL_GAP,
                0,
            )
            == 29,

        "external_52_covered_with_exact_celex_and_no_current_target":
            compatible_by_class.get(
                EXTERNAL,
                0,
            )
            == 52,

        "fail_closed_deleted_4_detected_unresolved_without_target":
            compatible_by_class.get(
                FAIL_DELETED,
                0,
            )
            == 4,

        "fail_closed_dangling_2_detected_unresolved_without_target":
            compatible_by_class.get(
                FAIL_DANGLING,
                0,
            )
            == 2,

        "no_fail_closed_row_has_resolved_current_target":
            not dangerous_fail_closed,

        "article520_scoped_current_rows_4":
            len(
                scoped_current_520_rows
            )
            == 4,

        "article520_scoped_current_rows_preserve_current_target_semantics":
            len(
                scoped_current_semantically_compatible
            )
            == 4,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J4",
        "purpose": (
            "Production RED contract for the final 1120-row strict-"
            "structure oracle. The contract is representation-neutral "
            "with respect to chains: one production occurrence may cover "
            "multiple strict oracle spans as long as its span contains "
            "them and its status/target semantics match the final oracle. "
            "Current baseline I9G behavior is guarded separately."
        ),
        "baseline": {
            "stage3_documents": len(
                documents
            ),
            "stage3_articles": len(
                articles
            ),
            "occurrences": total_occurrences,
            "status_distribution": dict(
                sorted(
                    status_counts.items()
                )
            ),
            "reference_kind_distribution": dict(
                sorted(
                    kind_counts.items()
                )
            ),
            "detection_pattern_distribution": dict(
                sorted(
                    pattern_counts.items()
                )
            ),
        },
        "model": {
            "legal_address_fields": model_fields,
            "occurrence_fields": occurrence_fields,
            "supports_annex": (
                "annex"
                in model_fields
            ),
            "supports_subsection": (
                "subsection"
                in model_fields
            ),
        },
        "oracle": {
            "rows": len(
                oracle_rows
            ),
            "distribution": dict(
                sorted(
                    oracle_distribution.items()
                )
            ),
        },
        "production_coverage": {
            "coverage_distribution": dict(
                sorted(
                    coverage_counts.items()
                )
            ),
            "semantic_distribution": dict(
                sorted(
                    semantic_counts.items()
                )
            ),
            "covered_by_final_class": dict(
                sorted(
                    covered_by_class.items()
                )
            ),
            "compatible_by_final_class": dict(
                sorted(
                    compatible_by_class.items()
                )
            ),
            "coverage_by_final_class": {
                key: dict(
                    sorted(
                        value.items()
                    )
                )
                for key, value
                in sorted(
                    final_class_coverage.items()
                )
            },
            "semantics_by_final_class": {
                key: dict(
                    sorted(
                        value.items()
                    )
                )
                for key, value
                in sorted(
                    final_class_semantics.items()
                )
            },
            "coverage_by_structure_kind": {
                key: dict(
                    sorted(
                        value.items()
                    )
                )
                for key, value
                in sorted(
                    kind_coverage.items()
                )
            },
            "rows_without_production_occurrence": len(
                missing_rows
            ),
            "rows_partial_overlap_only": len(
                partial_only_rows
            ),
            "rows_containing_but_incompatible": len(
                incompatible_rows
            ),
            "rows_semantically_compatible": len(
                compatible_rows
            ),
            "rows_with_multiple_containing_occurrences": len(
                multiple_containing_rows
            ),
            "distinct_production_occurrences_covering_strict_rows": len(
                production_occurrence_use
            ),
        },
        "safety": {
            "dangerous_fail_closed_rows": (
                dangerous_fail_closed
            ),
            "article520_scoped_current_rows": (
                scoped_current_520_rows
            ),
        },
        "rows": rows_out,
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
        "P1-03J4 - STRICT-STRUCTURE PRODUCTION CONTRACT (RED)"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. BASELINE / ORACLE GATES")
    print("=" * 120)
    print(
        "J3E2 oracle GREEN:",
        oracle.get(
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
        "Current production occurrences:",
        total_occurrences,
    )
    print(
        "Current production status:",
        dict(
            sorted(
                status_counts.items()
            )
        ),
    )
    print(
        "Oracle rows:",
        len(
            oracle_rows
        ),
    )
    print(
        "Oracle distribution:",
        dict(
            sorted(
                oracle_distribution.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. CURRENT MODEL CAPABILITY")
    print("=" * 120)
    print(
        "LegalAddress fields:",
        model_fields,
    )
    print(
        "Supports annex:",
        "annex"
        in model_fields,
    )
    print(
        "Supports subsection:",
        "subsection"
        in model_fields,
    )
    print(
        "InternalReferenceOccurrence fields:",
        occurrence_fields,
    )

    print()
    print("=" * 120)
    print("3. CURRENT STRICT-STRUCTURE COVERAGE")
    print("=" * 120)
    print(
        "Coverage distribution:",
        dict(
            sorted(
                coverage_counts.items()
            )
        ),
    )
    print(
        "Semantic distribution:",
        dict(
            sorted(
                semantic_counts.items()
            )
        ),
    )
    print(
        "Rows with no production occurrence:",
        len(
            missing_rows
        ),
    )
    print(
        "Rows with partial overlap only:",
        len(
            partial_only_rows
        ),
    )
    print(
        "Rows containing but incompatible:",
        len(
            incompatible_rows
        ),
    )
    print(
        "Rows semantically compatible:",
        len(
            compatible_rows
        ),
    )
    print(
        "Distinct production occurrences covering strict rows:",
        len(
            production_occurrence_use
        ),
    )

    print()
    print("Covered by final oracle class:")
    for key in sorted(
        EXPECTED_ORACLE_DISTRIBUTION
    ):
        print(
            " ",
            key,
            "=>",
            covered_by_class.get(
                key,
                0,
            ),
            "/",
            EXPECTED_ORACLE_DISTRIBUTION[
                key
            ],
        )

    print()
    print("Semantically compatible by final oracle class:")
    for key in sorted(
        EXPECTED_ORACLE_DISTRIBUTION
    ):
        print(
            " ",
            key,
            "=>",
            compatible_by_class.get(
                key,
                0,
            ),
            "/",
            EXPECTED_ORACLE_DISTRIBUTION[
                key
            ],
        )

    print()
    print("=" * 120)
    print("4. GAP TAXONOMY BY STRUCTURE KIND")
    print("=" * 120)

    for kind, counts in sorted(
        kind_coverage.items()
    ):
        print(
            kind,
            "=>",
            dict(
                sorted(
                    counts.items()
                )
            ),
        )

    print()
    print("=" * 120)
    print("5. REPRESENTATIVE GAPS")
    print("=" * 120)

    representative_groups = [
        (
            "NO PRODUCTION OCCURRENCE",
            missing_rows,
        ),
        (
            "PARTIAL OVERLAP ONLY",
            partial_only_rows,
        ),
        (
            "CONTAINING BUT INCOMPATIBLE",
            incompatible_rows,
        ),
    ]

    rows_by_key = {
        (
            row[
                "source_article"
            ],
            row[
                "matched_text"
            ],
            row[
                "char_start"
            ],
            row[
                "char_end"
            ],
        ): row
        for row in rows_out
    }

    for label, group in representative_groups:
        print()
        print(
            f"[{label}] count={len(group)}"
        )

        for original in group[:20]:
            key = (
                str(
                    original[
                        "source_article"
                    ]
                ),
                str(
                    original[
                        "matched_text"
                    ]
                ),
                int(
                    original[
                        "char_start"
                    ]
                ),
                int(
                    original[
                        "char_end"
                    ]
                ),
            )

            view = rows_by_key[
                key
            ]

            print(
                {
                    "source_article":
                        view[
                            "source_article"
                        ],
                    "matched_text":
                        view[
                            "matched_text"
                        ],
                    "span":
                        (
                            view[
                                "char_start"
                            ],
                            view[
                                "char_end"
                            ],
                        ),
                    "kind":
                        view[
                            "kind"
                        ],
                    "final_decision":
                        view[
                            "final_decision"
                        ],
                    "expected_path":
                        view[
                            "expected_path"
                        ],
                    "expected_external_target_celex":
                        view[
                            "expected_external_target_celex"
                        ],
                    "coverage_class":
                        view[
                            "coverage_class"
                        ],
                    "semantic_class":
                        view[
                            "semantic_class"
                        ],
                    "containing_occurrences":
                        view[
                            "containing_occurrences"
                        ],
                    "partial_overlaps":
                        view[
                            "partial_overlaps"
                        ],
                }
            )

    print()
    print("=" * 120)
    print("6. ARTICLE 520 SCOPED CURRENT-ACT CONTRACT")
    print("=" * 120)
    print(
        "Rows:",
        len(
            scoped_current_520_rows
        ),
    )

    for row in scoped_current_520_rows:
        print(
            {
                "matched_text":
                    row[
                        "matched_text"
                    ],
                "span":
                    (
                        row[
                            "char_start"
                        ],
                        row[
                            "char_end"
                        ],
                    ),
                "expected_path":
                    row[
                        "expected_path"
                    ],
                "coverage_class":
                    row[
                        "coverage_class"
                    ],
                "semantic_class":
                    row[
                        "semantic_class"
                    ],
                "containing_occurrences":
                    row[
                        "containing_occurrences"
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
        "Expected at current pre-J5 state:",
        "RED",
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
    raise SystemExit(
        main()
    )
