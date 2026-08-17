from __future__ import annotations

from collections import Counter
from hashlib import sha256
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
    / "test_p1_03j5c3d"
    / "final_reconciled_strict_structure_oracle_v3.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c3a_v3"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "ordinary_current_hierarchy_resolution_contract_v3_green.json"
)


EXPECTED_DOCUMENTS = 738
EXPECTED_ARTICLES = 737
EXPECTED_ACTIVE_PATHS = 185
EXPECTED_LEGACY = 4997
EXPECTED_CONTEXTUAL = 6117
EXPECTED_STRICT = 1120
EXPECTED_CURRENT_ALL = 976
EXPECTED_CURRENT_ORDINARY = 972
EXPECTED_SCOPED_CURRENT = 4
EXPECTED_FAIL_CLOSED = 6
EXPECTED_ORACLE_V3_SHA256 = (
    "1787ab5d6699427858b93dc49492418524ee1fd5cb29e7afc2230dd6bd25a2b9"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "6c7d15a69cbd9d98e7195183c35b681e38362e9512b5f5e23743df1e1ea257af"
)

EXPECTED_SINGLE_RESIDUAL_KEY = (
    "132A",
    "Section 3",
    1439,
    1448,
)

EXPECTED_SINGLE_RESIDUAL_PATH = (
    "part=3/title=II/chapter=6/section=3"
)

CURRENT_ACTIVE = "CURRENT_ACTIVE_HIERARCHY_TARGET"
FAIL_DELETED = "FAIL_CLOSED_DELETED_STRUCTURE"
FAIL_DANGLING = "FAIL_CLOSED_DANGLING_LOCAL_STRUCTURE_REFERENCE"

SCOPED_CURRENT_KEYS = {
    ("520", 3431, 3441),
    ("520", 3443, 3450),
    ("520", 3604, 3614),
    ("520", 3616, 3624),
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


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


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
            path_id(path)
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
    return (
        str(occurrence.source_celex),
        str(occurrence.source_article),
        str(occurrence.matched_text),
        int(occurrence.char_start),
        int(occurrence.char_end),
        str(occurrence.resolution_status),
        tuple(
            str(
                getattr(
                    target,
                    "canonical_id",
                    "",
                )
            )
            for target in occurrence.targets
        ),
        str(occurrence.reference_kind),
        str(occurrence.detection_pattern),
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


def contains_row(
    occurrence,
    row: dict,
) -> bool:
    return (
        int(occurrence.char_start)
        <= int(row["char_start"])
        and int(row["char_end"])
        <= int(occurrence.char_end)
    )


def row_key(row: dict) -> tuple[str, int, int]:
    return (
        str(row["source_article"]),
        int(row["char_start"]),
        int(row["char_end"]),
    )


def occurrence_view(occurrence) -> dict:
    return {
        "matched_text":
            str(occurrence.matched_text),
        "span": [
            int(occurrence.char_start),
            int(occurrence.char_end),
        ],
        "status":
            str(occurrence.resolution_status),
        "targets": [
            str(
                getattr(
                    target,
                    "canonical_id",
                    "",
                )
            )
            for target in occurrence.targets
        ],
        "kind":
            str(occurrence.reference_kind),
        "pattern":
            str(occurrence.detection_pattern),
        "effective_scope_celex":
            str(
                getattr(
                    occurrence,
                    "effective_scope_celex",
                    "",
                )
                or ""
            ),
        "external_target_celex":
            str(
                getattr(
                    occurrence,
                    "external_target_celex",
                    "",
                )
                or ""
            ),
    }


def main() -> int:
    for required in (
        CRR_XML,
        J3E2_JSON,
    ):
        if not required.exists():
            raise FileNotFoundError(
                required
            )

    production_hash = digest(
        ROOT
        / "modules"
        / "legal_addresses.py"
    )

    oracle_hash = digest(
        J3E2_JSON
    )

    oracle = json.loads(
        J3E2_JSON.read_text(
            encoding="utf-8"
        )
    )

    rows = list(
        oracle.get(
            "rows",
            [],
        )
    )

    current_rows = [
        row
        for row in rows
        if str(
            row.get(
                "final_decision",
                "",
            )
        )
        == CURRENT_ACTIVE
    ]

    scoped_current_rows = [
        row
        for row in current_rows
        if row_key(row)
        in SCOPED_CURRENT_KEYS
    ]

    ordinary_current_rows = [
        row
        for row in current_rows
        if row_key(row)
        not in SCOPED_CURRENT_KEYS
    ]

    fail_closed_rows = [
        row
        for row in rows
        if str(
            row.get(
                "final_decision",
                "",
            )
        )
        in {
            FAIL_DELETED,
            FAIL_DANGLING,
        }
    ]

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = parse_stage3()

    baseline_by_article = {}
    contextual_by_article = {}

    for article, document in articles.items():
        text = str(
            document.get(
                "text",
                "",
            )
        )

        baseline_by_article[article] = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        contextual_by_article[article] = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
                structure_context={
                    "source_path":
                        path_id(
                            article_paths[
                                article
                            ]
                        ),
                    "active_paths":
                        active_paths,
                },
            )
        )

    baseline_total = sum(
        len(rows_)
        for rows_ in baseline_by_article.values()
    )

    contextual_total = sum(
        len(rows_)
        for rows_ in contextual_by_article.values()
    )

    baseline_counter = Counter(
        occurrence_fingerprint(occurrence)
        for rows_ in baseline_by_article.values()
        for occurrence in rows_
    )

    contextual_counter = Counter(
        occurrence_fingerprint(occurrence)
        for rows_ in contextual_by_article.values()
        for occurrence in rows_
    )

    missing_legacy = (
        baseline_counter
        - contextual_counter
    )

    ordinary_covered = 0
    ordinary_compatible = 0
    ordinary_unresolved = 0
    ordinary_wrong = []

    for row in ordinary_current_rows:
        occurrences = [
            occurrence
            for occurrence
            in contextual_by_article.get(
                str(row["source_article"]),
                [],
            )
            if contains_row(
                occurrence,
                row,
            )
        ]

        if occurrences:
            ordinary_covered += 1

        compatible = [
            occurrence
            for occurrence in occurrences
            if (
                occurrence.resolution_status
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
                    for target
                    in occurrence.targets
                )
            )
        ]

        if compatible:
            ordinary_compatible += 1
            continue

        if any(
            occurrence.resolution_status
            == legal_addresses.UNRESOLVED
            for occurrence in occurrences
        ):
            ordinary_unresolved += 1

        ordinary_wrong.append(
            {
                "row": {
                    "source_article":
                        row["source_article"],
                    "matched_text":
                        row["matched_text"],
                    "span": [
                        row["char_start"],
                        row["char_end"],
                    ],
                    "kind":
                        row["kind"],
                    "expected_path":
                        row.get(
                            "final_current_target_path",
                            "",
                        ),
                },
                "containing_occurrences": [
                    occurrence_view(
                        occurrence
                    )
                    for occurrence
                    in occurrences
                ],
            }
        )

    single_residual_exact = (
        len(
            ordinary_wrong
        )
        == 1
        and str(
            ordinary_wrong[0][
                "row"
            ][
                "source_article"
            ]
        )
        == EXPECTED_SINGLE_RESIDUAL_KEY[0]
        and str(
            ordinary_wrong[0][
                "row"
            ][
                "matched_text"
            ]
        )
        == EXPECTED_SINGLE_RESIDUAL_KEY[1]
        and tuple(
            ordinary_wrong[0][
                "row"
            ][
                "span"
            ]
        )
        == EXPECTED_SINGLE_RESIDUAL_KEY[2:]
        and str(
            ordinary_wrong[0][
                "row"
            ][
                "expected_path"
            ]
        )
        == EXPECTED_SINGLE_RESIDUAL_PATH
    )

    single_residual_current_target = ""

    if (
        single_residual_exact
        and ordinary_wrong[0][
            "containing_occurrences"
        ]
    ):
        targets = ordinary_wrong[0][
            "containing_occurrences"
        ][0].get(
            "targets",
            [],
        )

        if targets:
            single_residual_current_target = str(
                targets[0]
            )

    scoped_current_state = []

    for row in scoped_current_rows:
        occurrences = [
            occurrence
            for occurrence
            in contextual_by_article.get(
                str(row["source_article"]),
                [],
            )
            if contains_row(
                occurrence,
                row,
            )
        ]

        scoped_current_state.append(
            {
                "row": {
                    "matched_text":
                        row["matched_text"],
                    "span": [
                        row["char_start"],
                        row["char_end"],
                    ],
                    "expected_path":
                        row.get(
                            "final_current_target_path",
                            "",
                        ),
                },
                "occurrences": [
                    occurrence_view(
                        occurrence
                    )
                    for occurrence
                    in occurrences
                ],
            }
        )

    scoped_current_preserved_unresolved = all(
        len(item["occurrences"]) == 1
        and item["occurrences"][0]["status"]
        == legal_addresses.UNRESOLVED
        and not item["occurrences"][0]["targets"]
        and item["occurrences"][0][
            "effective_scope_celex"
        ]
        == "32012R0648"
        for item in scoped_current_state
    )

    fail_closed_resolved = []

    for row in fail_closed_rows:
        occurrences = [
            occurrence
            for occurrence
            in contextual_by_article.get(
                str(row["source_article"]),
                [],
            )
            if contains_row(
                occurrence,
                row,
            )
        ]

        if any(
            occurrence.resolution_status
            == legal_addresses.RESOLVED
            and occurrence.targets
            for occurrence in occurrences
        ):
            fail_closed_resolved.append(
                {
                    "row": row,
                    "occurrences": [
                        occurrence_view(
                            occurrence
                        )
                        for occurrence
                        in occurrences
                    ],
                }
            )

    strict_occurrences = [
        occurrence
        for rows_ in contextual_by_article.values()
        for occurrence in rows_
        if occurrence.detection_pattern
        == "strict_structure"
    ]

    strict_status = Counter(
        occurrence.resolution_status
        for occurrence in strict_occurrences
    )

    checks = {
        "oracle_v3_hash_exact":
            oracle_hash
            == EXPECTED_ORACLE_V3_SHA256,

        "j3e2_oracle_green":
            bool(
                oracle.get(
                    "overall_diagnostic_green"
                )
            ),

        "stage3_documents_738":
            len(documents)
            == EXPECTED_DOCUMENTS,

        "stage3_articles_737":
            len(articles)
            == EXPECTED_ARTICLES,

        "hierarchy_parse_failures_0":
            not hierarchy_parse_failures,

        "active_structure_paths_185":
            len(active_paths)
            == EXPECTED_ACTIVE_PATHS,

        "strict_rows_1120":
            len(rows)
            == EXPECTED_STRICT,

        "current_rows_976":
            len(current_rows)
            == EXPECTED_CURRENT_ALL,

        "ordinary_current_rows_972":
            len(ordinary_current_rows)
            == EXPECTED_CURRENT_ORDINARY,

        "scoped_current_rows_4":
            len(scoped_current_rows)
            == EXPECTED_SCOPED_CURRENT,

        "scoped_current_exact_keys":
            {
                row_key(row)
                for row in scoped_current_rows
            }
            == SCOPED_CURRENT_KEYS,

        "fail_closed_rows_6":
            len(fail_closed_rows)
            == EXPECTED_FAIL_CLOSED,

        "legacy_baseline_4997":
            baseline_total
            == EXPECTED_LEGACY,

        "contextual_total_6117":
            contextual_total
            == EXPECTED_CONTEXTUAL,

        "legacy_missing_0":
            not missing_legacy,

        "all_972_ordinary_current_rows_covered":
            ordinary_covered
            == EXPECTED_CURRENT_ORDINARY,

        "production_hash_exact_post_j5c3e":
            production_hash
            == EXPECTED_LEGAL_ADDRESSES_SHA256,

        "ordinary_current_compatible_972_post_forward_parent_fix":
            ordinary_compatible
            == EXPECTED_CURRENT_ORDINARY,

        "ordinary_current_residual_count_0":
            len(
                ordinary_wrong
            )
            == 0,

        "all_972_ordinary_current_rows_resolved_to_oracle_path":
            ordinary_compatible
            == EXPECTED_CURRENT_ORDINARY,

        # Transitional guard: J5C3A must not yet let scope semantics
        # externalize the four Article 520 host-act references.
        "article520_scoped_current_4_still_unresolved_with_emir_scope":
            scoped_current_preserved_unresolved,

        "no_fail_closed_row_became_resolved":
            not fail_closed_resolved,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J5C3A-V3",
        "purpose": (
            "Post-fix GREEN contract using reconciled oracle V3. Verifies that "
            "all 972 ordinary current-act strict hierarchy references resolve "
            "to the exact oracle path after the generic forward-parent binding, "
            "while preserving legacy extraction, Article 520 scope hold, and "
            "fail-closed safety."
        ),
        "counts": {
            "oracle_rows":
                len(rows),
            "current_all":
                len(current_rows),
            "current_ordinary":
                len(ordinary_current_rows),
            "current_scoped_article520":
                len(scoped_current_rows),
            "fail_closed":
                len(fail_closed_rows),
            "baseline_occurrences":
                baseline_total,
            "contextual_occurrences":
                contextual_total,
            "strict_occurrences":
                len(strict_occurrences),
            "strict_status":
                dict(
                    sorted(
                        strict_status.items()
                    )
                ),
            "ordinary_covered":
                ordinary_covered,
            "ordinary_compatible":
                ordinary_compatible,
            "ordinary_residual_count":
                len(
                    ordinary_wrong
                ),
            "ordinary_residual_exact":
                single_residual_exact,
            "ordinary_residual_current_target":
                single_residual_current_target,
            "oracle_v3_sha256":
                oracle_hash,
            "legal_addresses_sha256":
                production_hash,
            "ordinary_unresolved":
                ordinary_unresolved,
            "legacy_missing_instances":
                sum(
                    missing_legacy.values()
                ),
            "fail_closed_resolved":
                len(
                    fail_closed_resolved
                ),
        },
        "article520_scoped_current":
            scoped_current_state,
        "ordinary_wrong_samples":
            ordinary_wrong[:40],
        "fail_closed_resolved_rows":
            fail_closed_resolved,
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
        "P1-03J5C3A V3 - ORDINARY CURRENT HIERARCHY RESOLUTION CONTRACT (GREEN)"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. ORACLE PARTITION")
    print("=" * 120)
    print(
        "Oracle rows:",
        len(rows),
    )
    print(
        "Current active rows:",
        len(current_rows),
    )
    print(
        "Ordinary current rows:",
        len(ordinary_current_rows),
    )
    print(
        "Article 520 scoped current rows:",
        len(scoped_current_rows),
    )
    print(
        "Fail-closed rows:",
        len(fail_closed_rows),
    )

    print()
    print("=" * 120)
    print("2. PRODUCTION BASELINES")
    print("=" * 120)
    print(
        "Legacy/no-context occurrences:",
        baseline_total,
    )
    print(
        "Contextual occurrences:",
        contextual_total,
    )
    print(
        "Legacy missing instances:",
        sum(
            missing_legacy.values()
        ),
    )
    print(
        "Strict occurrences:",
        len(strict_occurrences),
    )
    print(
        "Strict status:",
        dict(
            sorted(
                strict_status.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. ORDINARY CURRENT-ACT RESOLUTION")
    print("=" * 120)
    print(
        "Covered:",
        ordinary_covered,
        "/",
        EXPECTED_CURRENT_ORDINARY,
    )
    print(
        "Oracle V3 SHA256:",
        oracle_hash,
    )
    print(
        "Resolved to oracle V3 path:",
        ordinary_compatible,
        "/",
        EXPECTED_CURRENT_ORDINARY,
    )
    print(
        "Still unresolved:",
        ordinary_unresolved,
    )
    print(
        "Residual incompatible rows:",
        len(
            ordinary_wrong
        ),
    )
    print(
        "legal_addresses.py SHA256:",
        production_hash,
    )

    print()
    print("First incompatible samples:")

    for row in ordinary_wrong[:20]:
        print(row)

    print()
    print("=" * 120)
    print("4. ARTICLE 520 SCOPED CURRENT-ACT HOLD")
    print("=" * 120)

    for row in scoped_current_state:
        print(row)

    print()
    print(
        "All 4 preserved unresolved with EMIR effective scope:",
        scoped_current_preserved_unresolved,
    )

    print()
    print("=" * 120)
    print("5. FAIL-CLOSED SAFETY")
    print("=" * 120)
    print(
        "Fail-closed rows that became RESOLVED:",
        len(
            fail_closed_resolved
        ),
    )

    for row in fail_closed_resolved:
        print(row)

    print()
    print("=" * 120)
    print("6. ASSERTIONS")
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
    print("7. RESULT")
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
        "Expected at post-J5C3E state:",
        "GREEN",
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
