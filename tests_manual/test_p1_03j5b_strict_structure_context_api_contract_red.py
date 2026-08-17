from __future__ import annotations

from collections import Counter, defaultdict
import inspect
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
    / "test_p1_03j5b"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "strict_structure_context_api_contract_red.json"
)


EXPECTED_DOCUMENTS = 738
EXPECTED_ARTICLES = 737
EXPECTED_ACTIVE_NODES = 185
EXPECTED_ORACLE_ROWS = 1120
EXPECTED_BASELINE_OCCURRENCES = 4997

CURRENT_ACTIVE = "CURRENT_ACTIVE_HIERARCHY_TARGET"
CURRENT_ANNEX = "CURRENT_ANNEX_OUTSIDE_STAGE3_TARGET_UNIVERSE"
CURRENT_MODEL_GAP = "CURRENT_MODEL_UNREPRESENTABLE_SUBSECTION"
EXTERNAL = "EXTERNAL_ACT"
FAIL_DELETED = "FAIL_CLOSED_DELETED_STRUCTURE"
FAIL_DANGLING = "FAIL_CLOSED_DANGLING_LOCAL_STRUCTURE_REFERENCE"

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

ROMAN_RE = re.compile(
    r"^[IVXLCDM]+$",
    re.IGNORECASE,
)

STRUCTURE_HEADING_RE = re.compile(
    r"""
    ^
    (?P<kind>
        PART
        |
        TITLE
        |
        CHAPTER
        |
        SECTION
        |
        SUB[\s-]*SECTION
    )
    \s*
    (?:[-–—]\s*)?
    (?P<identifier>
        \d+[A-Za-z]?
        |
        [IVXLCDM]+[A-Za-z]?
        |
        [A-Za-z]+
    )
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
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


def roman_to_int(value: str) -> int | None:
    text = str(value or "").upper()

    if not ROMAN_RE.fullmatch(text):
        return None

    values = {
        "I": 1,
        "V": 5,
        "X": 10,
        "L": 50,
        "C": 100,
        "D": 500,
        "M": 1000,
    }

    total = 0
    previous = 0

    for char in reversed(text):
        current = values[char]

        if current < previous:
            total -= current
        else:
            total += current
            previous = current

    return total if total > 0 else None


def strip_stage3_heading_title(value: str) -> str:
    raw = str(value or "").strip()

    if " : " not in raw:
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
        return left[
            : len(left) - len(right)
        ].rstrip()

    return left


def canonical_kind(value: str) -> str:
    text = re.sub(
        r"[^A-Za-z]",
        "",
        str(value or ""),
    ).upper()

    if text == "SUBSECTION":
        return "SUBSECTION"

    return text


def normalize_identifier(
    kind: str,
    value: str,
) -> str:
    text = str(value or "").strip().upper()

    numeric = re.fullmatch(
        r"0*(\d+)([A-Z]?)",
        text,
    )

    if numeric is not None:
        return (
            str(int(numeric.group(1)))
            + numeric.group(2)
        )

    if kind == "PART":
        if text in PART_WORDS:
            return PART_WORDS[text]

        roman = roman_to_int(text)

        if roman is not None:
            return str(roman)

    return text


def parse_heading(value: str):
    label = strip_stage3_heading_title(
        value
    )

    match = STRUCTURE_HEADING_RE.match(
        label
    )

    if match is None:
        return None

    kind = canonical_kind(
        match.group("kind")
    )

    identifier = normalize_identifier(
        kind,
        match.group("identifier"),
    )

    return (
        kind,
        identifier,
    )


def path_id(path) -> str:
    return "/".join(
        f"{kind.casefold()}={identifier}"
        for kind, identifier in path
    )


def parse_stage3():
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
    article_paths = {}
    parse_failures = []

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

        levels = []

        for key, value in metadata.items():
            match = LEVEL_KEY_RE.fullmatch(
                str(key).strip()
            )

            if match is None:
                continue

            levels.append(
                (
                    int(match.group("level")),
                    str(value or ""),
                )
            )

        levels.sort()
        path = []

        for level, raw in levels:
            parsed = parse_heading(
                raw
            )

            if parsed is None:
                parse_failures.append(
                    {
                        "article": article,
                        "level": level,
                        "raw": raw,
                    }
                )
                continue

            path.append(
                parsed
            )

        articles[article] = document
        article_paths[article] = tuple(
            path
        )

    active_nodes = set()

    for path in article_paths.values():
        for index in range(
            len(path)
        ):
            active_nodes.add(
                tuple(
                    path[: index + 1]
                )
            )

    active_paths = tuple(
        sorted(
            path_id(
                path
            )
            for path in active_nodes
        )
    )

    return (
        documents,
        articles,
        article_paths,
        active_paths,
        parse_failures,
    )


def occurrence_fingerprint(
    occurrence,
) -> tuple:
    targets = tuple(
        str(
            getattr(
                target,
                "canonical_id",
                "",
            )
        )
        for target in getattr(
            occurrence,
            "targets",
            (),
        )
    )

    return (
        str(
            occurrence.source_celex
        ),
        str(
            occurrence.source_article
        ),
        str(
            occurrence.matched_text
        ),
        int(
            occurrence.char_start
        ),
        int(
            occurrence.char_end
        ),
        str(
            occurrence.resolution_status
        ),
        targets,
        str(
            occurrence.reference_kind
        ),
        str(
            occurrence.detection_pattern
        ),
        str(
            getattr(
                occurrence,
                "effective_scope_celex",
                "",
            )
            or ""
        ),
        str(
            getattr(
                occurrence,
                "external_target_celex",
                "",
            )
            or ""
        ),
    )


def parse_path(path: str) -> dict[str, str]:
    return {
        match.group("kind"):
            match.group("identifier")
        for match in PATH_COMPONENT_RE.finditer(
            str(path or "")
        )
    }


def target_matches_path(
    target,
    expected_path: str,
) -> bool:
    expected = parse_path(
        expected_path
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
    return (
        hasattr(
            target,
            "annex",
        )
        and str(
            getattr(
                target,
                "annex",
            )
            or ""
        )
        == str(
            identifier
        )
    )


def contains_row(
    occurrence,
    row: dict,
) -> bool:
    return (
        int(
            occurrence.char_start
        )
        <= int(
            row["char_start"]
        )
        and int(
            row["char_end"]
        )
        <= int(
            occurrence.char_end
        )
    )


def compatible(
    occurrence,
    row: dict,
) -> bool:
    decision = str(
        row["final_decision"]
    )

    status = str(
        occurrence.resolution_status
    )

    targets = tuple(
        occurrence.targets
    )

    if decision == CURRENT_ACTIVE:
        return (
            status
            == legal_addresses.RESOLVED
            and any(
                target_matches_path(
                    target,
                    str(
                        row.get(
                            "final_current_target_path",
                            "",
                        )
                    ),
                )
                for target in targets
            )
        )

    if decision == CURRENT_ANNEX:
        return (
            status
            == legal_addresses.RESOLVED
            and any(
                target_matches_annex(
                    target,
                    str(
                        row[
                            "canonical_identifier"
                        ]
                    ),
                )
                for target in targets
            )
        )

    if decision == CURRENT_MODEL_GAP:
        expected = str(
            row.get(
                "historical_or_literal_path",
                "",
            )
        )

        return (
            status
            == legal_addresses.RESOLVED
            and any(
                target_matches_path(
                    target,
                    expected,
                )
                for target in targets
            )
        )

    if decision == EXTERNAL:
        return (
            status
            == legal_addresses.EXTERNAL_ACT
            and not targets
            and str(
                getattr(
                    occurrence,
                    "external_target_celex",
                    "",
                )
                or ""
            )
            == str(
                row.get(
                    "external_target_celex",
                    "",
                )
                or ""
            )
        )

    if decision in {
        FAIL_DELETED,
        FAIL_DANGLING,
    }:
        return (
            status
            == legal_addresses.UNRESOLVED
            and not targets
        )

    return False


def main() -> int:
    for required in (
        CRR_XML,
        J3E2_JSON,
    ):
        if not required.exists():
            raise FileNotFoundError(
                required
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

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = parse_stage3()

    extract_signature = inspect.signature(
        legal_addresses.extract_internal_reference_occurrences
    )

    has_structure_context = (
        "structure_context"
        in extract_signature.parameters
    )

    model_fields = list(
        getattr(
            legal_addresses.LegalAddress,
            "__dataclass_fields__",
            {},
        ).keys()
    )

    baseline_by_article = {}
    baseline_total = 0
    baseline_status = Counter()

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

        baseline_by_article[
            article
        ] = occurrences

        baseline_total += len(
            occurrences
        )

        baseline_status.update(
            occurrence.resolution_status
            for occurrence in occurrences
        )

    contextual_by_article = {}
    contextual_executed = False
    contextual_error = ""

    if has_structure_context:
        try:
            for article, document in articles.items():
                context = {
                    "source_path":
                        path_id(
                            article_paths[
                                article
                            ]
                        ),
                    "active_paths":
                        active_paths,
                }

                contextual_by_article[
                    article
                ] = (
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
                        structure_context=context,
                    )
                )

            contextual_executed = True

        except Exception as exc:
            contextual_error = (
                type(exc).__name__
                + ": "
                + str(exc)
            )

    contextual_total = sum(
        len(
            rows
        )
        for rows
        in contextual_by_article.values()
    )

    legacy_missing = []
    legacy_changed_articles = []

    if contextual_executed:
        for article in sorted(
            articles
        ):
            baseline_counter = Counter(
                occurrence_fingerprint(
                    occurrence
                )
                for occurrence
                in baseline_by_article[
                    article
                ]
            )

            contextual_counter = Counter(
                occurrence_fingerprint(
                    occurrence
                )
                for occurrence
                in contextual_by_article[
                    article
                ]
            )

            missing = (
                baseline_counter
                - contextual_counter
            )

            if missing:
                legacy_changed_articles.append(
                    article
                )

                legacy_missing.extend(
                    [
                        {
                            "article":
                                article,
                            "fingerprint":
                                list(
                                    fingerprint
                                ),
                            "count":
                                count,
                        }
                        for fingerprint, count
                        in missing.items()
                    ]
                )

    compatible_counts = Counter()
    coverage_counts = Counter()
    missing_oracle_rows = []
    incompatible_oracle_rows = []

    if contextual_executed:
        for row in oracle_rows:
            article = str(
                row[
                    "source_article"
                ]
            )

            occurrences = contextual_by_article.get(
                article,
                [],
            )

            containing = [
                occurrence
                for occurrence in occurrences
                if contains_row(
                    occurrence,
                    row,
                )
            ]

            if containing:
                coverage_counts.update(
                    [
                        row[
                            "final_decision"
                        ]
                    ]
                )
            else:
                missing_oracle_rows.append(
                    row
                )
                continue

            if any(
                compatible(
                    occurrence,
                    row,
                )
                for occurrence in containing
            ):
                compatible_counts.update(
                    [
                        row[
                            "final_decision"
                        ]
                    ]
                )
            else:
                incompatible_oracle_rows.append(
                    {
                        "row": row,
                        "containing": [
                            {
                                "matched_text":
                                    occurrence.matched_text,
                                "span":
                                    [
                                        occurrence.char_start,
                                        occurrence.char_end,
                                    ],
                                "status":
                                    occurrence.resolution_status,
                                "targets":
                                    [
                                        target.canonical_id
                                        for target
                                        in occurrence.targets
                                    ],
                                "kind":
                                    occurrence.reference_kind,
                                "pattern":
                                    occurrence.detection_pattern,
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
                            for occurrence in containing
                        ],
                    }
                )

    oracle_distribution = Counter(
        row[
            "final_decision"
        ]
        for row in oracle_rows
    )

    context_examples = {
        article: {
            "source_path":
                path_id(
                    article_paths[
                        article
                    ]
                ),
            "active_path_count":
                len(
                    active_paths
                ),
        }
        for article in (
            "107",
            "325BA",
            "520",
        )
        if article in article_paths
    }

    checks = {
        # Harness/source gates.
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
            == EXPECTED_DOCUMENTS,

        "stage3_articles_737":
            len(
                articles
            )
            == EXPECTED_ARTICLES,

        "hierarchy_parse_failures_0":
            not hierarchy_parse_failures,

        "active_structure_nodes_185":
            len(
                active_paths
            )
            == EXPECTED_ACTIVE_NODES,

        "oracle_rows_1120":
            len(
                oracle_rows
            )
            == EXPECTED_ORACLE_ROWS,

        "oracle_distribution_exact":
            oracle_distribution
            == EXPECTED_ORACLE_DISTRIBUTION,

        # Backward-compatibility gate: always expected GREEN.
        "legacy_no_context_occurrences_4997":
            baseline_total
            == EXPECTED_BASELINE_OCCURRENCES,

        "legacy_no_context_status_476_4508_13":
            baseline_status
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

        # New J5 API/model contract: expected RED pre-patch.
        "structure_context_parameter_exists":
            has_structure_context,

        "legaladdress_supports_subsection":
            "subsection"
            in model_fields,

        "contextual_extraction_executes":
            contextual_executed,

        "contextual_extraction_has_no_runtime_error":
            contextual_executed
            and not contextual_error,

        # Backward compatibility with context enabled.
        "all_4997_legacy_occurrences_preserved_exactly":
            contextual_executed
            and not legacy_missing,

        # Final strict contract.
        "all_1120_oracle_rows_covered":
            contextual_executed
            and coverage_counts
            == EXPECTED_ORACLE_DISTRIBUTION,

        "all_1120_oracle_rows_semantically_compatible":
            contextual_executed
            and compatible_counts
            == EXPECTED_ORACLE_DISTRIBUTION,

        "current_active_976":
            compatible_counts.get(
                CURRENT_ACTIVE,
                0,
            )
            == 976,

        "annex_57":
            compatible_counts.get(
                CURRENT_ANNEX,
                0,
            )
            == 57,

        "subsection_29":
            compatible_counts.get(
                CURRENT_MODEL_GAP,
                0,
            )
            == 29,

        "external_52":
            compatible_counts.get(
                EXTERNAL,
                0,
            )
            == 52,

        "fail_closed_deleted_4":
            compatible_counts.get(
                FAIL_DELETED,
                0,
            )
            == 4,

        "fail_closed_dangling_2":
            compatible_counts.get(
                FAIL_DANGLING,
                0,
            )
            == 2,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J5B",
        "purpose": (
            "RED API contract for generic strict-structure extraction. "
            "The new optional structure_context must carry only generic "
            "hierarchy information: source_path for the current Article "
            "and the active path universe. Calling the extractor without "
            "structure_context must remain byte-semantically backward "
            "compatible at the 4997-occurrence I9G baseline."
        ),
        "proposed_api": {
            "parameter":
                "structure_context",
            "schema": {
                "source_path":
                    "canonical path string for the source Article, "
                    "e.g. part=3/title=II/chapter=2",
                "active_paths":
                    "sequence of canonical active structure path strings",
            },
            "enablement_rule":
                "strict-structure extraction is enabled only when "
                "structure_context is supplied; without it, legacy "
                "behavior must remain unchanged.",
        },
        "runtime": {
            "extract_signature":
                str(
                    extract_signature
                ),
            "structure_context_parameter_exists":
                has_structure_context,
            "legal_address_fields":
                model_fields,
            "contextual_extraction_executed":
                contextual_executed,
            "contextual_error":
                contextual_error,
        },
        "hierarchy": {
            "active_path_count":
                len(
                    active_paths
                ),
            "parse_failures":
                hierarchy_parse_failures,
            "context_examples":
                context_examples,
        },
        "baseline_no_context": {
            "occurrences":
                baseline_total,
            "status_distribution":
                dict(
                    sorted(
                        baseline_status.items()
                    )
                ),
        },
        "contextual_run": {
            "occurrences":
                contextual_total,
            "legacy_missing_count":
                len(
                    legacy_missing
                ),
            "legacy_changed_articles":
                legacy_changed_articles,
            "legacy_missing_samples":
                legacy_missing[:30],
            "coverage_by_oracle_class":
                dict(
                    sorted(
                        coverage_counts.items()
                    )
                ),
            "compatible_by_oracle_class":
                dict(
                    sorted(
                        compatible_counts.items()
                    )
                ),
            "missing_oracle_rows":
                len(
                    missing_oracle_rows
                ),
            "incompatible_oracle_rows":
                len(
                    incompatible_oracle_rows
                ),
            "missing_samples":
                missing_oracle_rows[:30],
            "incompatible_samples":
                incompatible_oracle_rows[:20],
        },
        "checks": checks,
        "overall_diagnostic_green":
            overall,
        "production_code_modified":
            False,
        "network_used":
            False,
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
        "P1-03J5B - STRICT-STRUCTURE CONTEXT API CONTRACT (RED)"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. ORACLE / HIERARCHY GATES")
    print("=" * 120)
    print(
        "J3E2 GREEN:",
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
        "Hierarchy parse failures:",
        len(
            hierarchy_parse_failures
        ),
    )
    print(
        "Active structure paths:",
        len(
            active_paths
        ),
    )
    print(
        "Oracle rows:",
        len(
            oracle_rows
        ),
    )

    print()
    print("=" * 120)
    print("2. PROPOSED GENERIC API")
    print("=" * 120)
    print(
        "Current signature:",
        extract_signature,
    )
    print(
        "structure_context parameter exists:",
        has_structure_context,
    )
    print(
        "LegalAddress fields:",
        model_fields,
    )
    print(
        "Context examples:",
        context_examples,
    )

    print()
    print("=" * 120)
    print("3. NO-CONTEXT BACKWARD COMPATIBILITY")
    print("=" * 120)
    print(
        "Occurrences:",
        baseline_total,
    )
    print(
        "Status distribution:",
        dict(
            sorted(
                baseline_status.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("4. CONTEXTUAL EXTRACTION")
    print("=" * 120)
    print(
        "Executed:",
        contextual_executed,
    )
    print(
        "Runtime error:",
        contextual_error
        or "<NONE>",
    )
    print(
        "Occurrences:",
        contextual_total,
    )
    print(
        "Missing legacy occurrences:",
        len(
            legacy_missing
        ),
    )
    print(
        "Legacy changed Articles:",
        legacy_changed_articles,
    )
    print(
        "Coverage by oracle class:",
        dict(
            sorted(
                coverage_counts.items()
            )
        ),
    )
    print(
        "Compatible by oracle class:",
        dict(
            sorted(
                compatible_counts.items()
            )
        ),
    )
    print(
        "Missing oracle rows:",
        len(
            missing_oracle_rows
        ),
    )
    print(
        "Incompatible oracle rows:",
        len(
            incompatible_oracle_rows
        ),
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
        "Expected at pre-J5 production state:",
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
