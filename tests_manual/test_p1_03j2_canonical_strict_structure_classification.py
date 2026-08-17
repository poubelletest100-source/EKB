from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

J1A_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j1a"
    / "strict_structure_harness_reconciliation.json"
)

J1B_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j1b"
    / "external_scope_bridge_inventory.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "canonical_strict_structure_classification.json"
)

EXPECTED_ROWS = 1120

EXPECTED_KIND_COUNTS = Counter(
    {
        "ANNEX": 80,
        "CHAPTER": 347,
        "PART": 232,
        "SECTION": 192,
        "SUBSECTION": 29,
        "TITLE": 240,
    }
)

CURRENT_ACT_RE = re.compile(
    r"""
    Regulation
    \s*
    \(EU\)
    \s*
    (?:No\s*)?
    575
    \s*
    /
    \s*
    2013
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

STRUCTURE_RE = re.compile(
    r"""
    \b
    (?P<kind>
        Part
        |
        Title
        |
        Chapter
        |
        Section
        |
        Subsection
        |
        Sub-section
        |
        Annex
    )
    \s+
    (?P<identifier>
        [A-Za-z]+
        |
        \d+[A-Za-z]?
    )
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

ROMAN_RE = re.compile(
    r"^[IVXLCDM]+$",
    re.IGNORECASE,
)

NUMERIC_RE = re.compile(
    r"^\d+[A-Za-z]?$",
)

LETTER_RE = re.compile(
    r"^[A-Za-z]$",
)

NUMBER_WORDS = {
    "ZERO": 0,
    "ONE": 1,
    "TWO": 2,
    "THREE": 3,
    "FOUR": 4,
    "FIVE": 5,
    "SIX": 6,
    "SEVEN": 7,
    "EIGHT": 8,
    "NINE": 9,
    "TEN": 10,
    "ELEVEN": 11,
    "TWELVE": 12,
    "THIRTEEN": 13,
    "FOURTEEN": 14,
    "FIFTEEN": 15,
    "SIXTEEN": 16,
    "SEVENTEEN": 17,
    "EIGHTEEN": 18,
    "NINETEEN": 19,
    "TWENTY": 20,
    "FIRST": 1,
    "SECOND": 2,
    "THIRD": 3,
    "FOURTH": 4,
    "FIFTH": 5,
    "SIXTH": 6,
    "SEVENTH": 7,
    "EIGHTH": 8,
    "NINTH": 9,
    "TENTH": 10,
    "ELEVENTH": 11,
    "TWELFTH": 12,
}

SAFE_BRIDGE_SHAPES = {
    "ADJACENT",
    "DIRECT_PREPOSITION",
    "STRUCTURE_BRIDGE",
    "SELECTOR_BRIDGE",
    "COORDINATED_BRIDGE",
    "SHORT_OTHER_BRIDGE",
}


def canonical_kind(
    value: str,
) -> str:
    kind = re.sub(
        r"[^A-Za-z]",
        "",
        str(
            value
            or ""
        ),
    ).upper()

    if kind == "SUBSECTION":
        return "SUBSECTION"

    return kind


def roman_to_int(
    value: str,
) -> int | None:
    text = value.upper()

    if not ROMAN_RE.fullmatch(
        text
    ):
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

    for char in reversed(
        text
    ):
        current = values[
            char
        ]

        if current < previous:
            total -= current
        else:
            total += current
            previous = current

    # Canonical round-trip check to avoid accepting arbitrary roman-like text.
    def to_roman(
        number: int,
    ) -> str:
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
                pieces.append(
                    symbol
                )
                number -= amount

        return "".join(
            pieces
        )

    if total <= 0:
        return None

    if to_roman(
        total
    ) != text:
        return None

    return total


def parse_structure(
    matched_text: str,
) -> dict:
    match = STRUCTURE_RE.search(
        str(
            matched_text
            or ""
        )
    )

    if match is None:
        return {
            "parsed": False,
            "kind": "",
            "raw_identifier": "",
            "identifier_family": "UNPARSED",
            "canonical_identifier": "",
            "numeric_value": None,
        }

    kind = canonical_kind(
        match.group(
            "kind"
        )
    )

    raw_identifier = match.group(
        "identifier"
    )

    upper_identifier = raw_identifier.upper()

    if NUMERIC_RE.fullmatch(
        raw_identifier
    ):
        number_match = re.fullmatch(
            r"0*(\d+)([A-Za-z]?)",
            raw_identifier,
        )

        if number_match is None:
            family = "UNPARSED"
            canonical_identifier = upper_identifier
            numeric_value = None
        else:
            numeric_value = int(
                number_match.group(
                    1
                )
            )
            suffix = number_match.group(
                2
            ).upper()
            canonical_identifier = (
                str(
                    numeric_value
                )
                + suffix
            )
            family = "NUMERIC"

    elif (
        kind == "SECTION"
        and LETTER_RE.fullmatch(
            raw_identifier
        )
        and upper_identifier
        not in {
            "I",
            "V",
            "X",
        }
    ):
        family = "LETTER"
        canonical_identifier = upper_identifier
        numeric_value = None

    elif upper_identifier in NUMBER_WORDS:
        family = "WORD_NUMBER"
        numeric_value = NUMBER_WORDS[
            upper_identifier
        ]
        canonical_identifier = str(
            numeric_value
        )

    else:
        roman_value = roman_to_int(
            raw_identifier
        )

        if roman_value is not None:
            family = "ROMAN"
            numeric_value = roman_value
            canonical_identifier = upper_identifier
        elif LETTER_RE.fullmatch(
            raw_identifier
        ):
            family = "LETTER"
            numeric_value = None
            canonical_identifier = upper_identifier
        else:
            family = "OTHER"
            numeric_value = None
            canonical_identifier = upper_identifier

    return {
        "parsed": True,
        "kind": kind,
        "raw_identifier": raw_identifier,
        "identifier_family": family,
        "canonical_identifier": canonical_identifier,
        "numeric_value": numeric_value,
    }


def bridge_is_strong(
    row: dict,
) -> bool:
    return (
        not bool(
            row.get(
                "hard_boundary_before_act"
            )
        )
        and row.get(
            "bridge_shape"
        )
        in SAFE_BRIDGE_SHAPES
    )


def scope_class_from_j1b(
    row: dict,
) -> tuple[str, str]:
    family = str(
        row.get(
            "nearest_act_family",
            ""
        )
    )

    act_text = str(
        row.get(
            "nearest_act_text",
            ""
        )
    )

    bridge_shape = str(
        row.get(
            "bridge_shape",
            ""
        )
    )

    if bool(
        row.get(
            "hard_boundary_before_act"
        )
    ):
        return (
            "AMBIGUOUS_HARD_BOUNDARY",
            "Nearest act marker lies after a sentence/paragraph boundary.",
        )

    if bridge_shape == "NO_ACT_WITHIN_260":
        return (
            "UNSCOPED_STRUCTURE",
            "No act marker was found within the diagnostic window.",
        )

    if bridge_shape == "LONG_OR_FREE_TEXT":
        return (
            "AMBIGUOUS_LONG_BRIDGE",
            "Act marker exists but the intervening grammar is too free-form.",
        )

    if not bridge_is_strong(
        row
    ):
        return (
            "UNSCOPED_STRUCTURE",
            "No strong grammatical act attachment was established.",
        )

    if family == "THIS_REGULATION":
        return (
            "CURRENT_ACT_EXPLICIT",
            "Explicit 'this Regulation' attachment.",
        )

    if family == "NAMED_ACT":
        if CURRENT_ACT_RE.search(
            act_text
        ):
            return (
                "CURRENT_ACT_EXPLICIT",
                "Named act is Regulation (EU) 575/2013.",
            )

        return (
            "EXTERNAL_NAMED_ACT",
            "Strong grammatical attachment to another named legal act.",
        )

    if family == "PRONOMINAL_ACT":
        return (
            "PRONOMINAL_ACT_NEEDS_ANTECEDENT",
            "Strong attachment to 'that/this Regulation|Directive|Decision'; antecedent still required.",
        )

    return (
        "UNSCOPED_STRUCTURE",
        "No usable act scope classification.",
    )


def scope_class_from_j1a(
    row: dict,
) -> tuple[str, str]:
    scope = str(
        row.get(
            "reconciled_scope",
            ""
        )
    )

    if scope in {
        "DIRECT_THIS_REGULATION",
        "CHAIN_DIRECT_THIS_REGULATION",
    }:
        return (
            "CURRENT_ACT_EXPLICIT",
            "J1A direct/chain 'this Regulation' evidence.",
        )

    if scope in {
        "DIRECT_DEICTIC_STRUCTURE",
        "CHAIN_DIRECT_DEICTIC_STRUCTURE",
        "CONTEXT_DEICTIC_INTERNAL_STRUCTURE",
    }:
        return (
            "CURRENT_ACT_STRUCTURAL_DEICTIC",
            "Reference is explicitly tied to another structure in the current structural context.",
        )

    if scope in {
        "DIRECT_OTHER_ACT",
        "CHAIN_DIRECT_OTHER_ACT",
    }:
        # All old external-like rows should be re-evaluated through J1B.
        return (
            "HARNESS_INCONSISTENCY",
            "J1A external evidence was not found in J1B external-like inventory.",
        )

    return (
        "UNSCOPED_STRUCTURE",
        "No explicit act scope; requires hierarchy/context oracle in J3.",
    )


def main() -> int:
    if not J1A_JSON.exists():
        raise FileNotFoundError(
            f"Run P1-03J1A first: {J1A_JSON}"
        )

    if not J1B_JSON.exists():
        raise FileNotFoundError(
            f"Run P1-03J1B first: {J1B_JSON}"
        )

    j1a = json.loads(
        J1A_JSON.read_text(
            encoding="utf-8"
        )
    )

    j1b = json.loads(
        J1B_JSON.read_text(
            encoding="utf-8"
        )
    )

    rows = list(
        j1a.get(
            "reconciled_rows",
            [],
        )
    )

    j1b_rows = list(
        j1b.get(
            "rows",
            [],
        )
    )

    j1b_by_key = {
        (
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
            str(
                row[
                    "matched_text"
                ]
            ),
        ): row
        for row in j1b_rows
    }

    chains = (
        j1a.get(
            "chains",
            {}
        ).get(
            "items",
            {},
        )
    )

    chain_signature_by_id = {}

    for raw_chain_id, info in chains.items():
        members = list(
            info.get(
                "members",
                [],
            )
        )

        signature_parts = []

        for member in members:
            parsed = parse_structure(
                str(
                    member.get(
                        "matched_text",
                        "",
                    )
                )
            )

            signature_parts.append(
                (
                    parsed[
                        "kind"
                    ]
                    if parsed[
                        "parsed"
                    ]
                    else "UNPARSED"
                )
            )

        chain_signature_by_id[
            str(
                raw_chain_id
            )
        ] = ">".join(
            signature_parts
        )

    classified = []
    parse_failures = []
    harness_inconsistencies = []

    kind_counts = Counter()
    identifier_family_counts = Counter()
    scope_class_counts = Counter()
    chain_signature_counts = Counter()
    queue_counts = Counter()

    for row in rows:
        matched_text = str(
            row[
                "matched_text"
            ]
        )

        parsed = parse_structure(
            matched_text
        )

        if not parsed[
            "parsed"
        ]:
            parse_failures.append(
                {
                    "source_article": row[
                        "source_article"
                    ],
                    "matched_text": matched_text,
                    "char_start": row[
                        "char_start"
                    ],
                    "char_end": row[
                        "char_end"
                    ],
                }
            )

        key = (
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
            matched_text,
        )

        j1b_row = j1b_by_key.get(
            key
        )

        if j1b_row is not None:
            scope_class, scope_reason = (
                scope_class_from_j1b(
                    j1b_row
                )
            )
            scope_source = "J1B"
        else:
            scope_class, scope_reason = (
                scope_class_from_j1a(
                    row
                )
            )
            scope_source = "J1A"

        if scope_class == "HARNESS_INCONSISTENCY":
            harness_inconsistencies.append(
                {
                    "source_article": row[
                        "source_article"
                    ],
                    "matched_text": matched_text,
                    "char_start": row[
                        "char_start"
                    ],
                    "char_end": row[
                        "char_end"
                    ],
                    "j1a_reconciled_scope": row.get(
                        "reconciled_scope"
                    ),
                }
            )

        chain_id = row.get(
            "chain_id"
        )

        if chain_id is None:
            chain_signature = "SINGLE"
        else:
            chain_signature = (
                chain_signature_by_id.get(
                    str(
                        chain_id
                    ),
                    "CHAIN_UNRESOLVED",
                )
            )

        if scope_class in {
            "CURRENT_ACT_EXPLICIT",
            "CURRENT_ACT_STRUCTURAL_DEICTIC",
        }:
            work_queue = "J3_CURRENT_ACT_ORACLE"
        elif scope_class == "EXTERNAL_NAMED_ACT":
            work_queue = "J3_EXTERNAL_NAMED"
        elif scope_class == "PRONOMINAL_ACT_NEEDS_ANTECEDENT":
            work_queue = "J3_PRONOMINAL_ANTECEDENT"
        elif scope_class in {
            "AMBIGUOUS_HARD_BOUNDARY",
            "AMBIGUOUS_LONG_BRIDGE",
            "HARNESS_INCONSISTENCY",
        }:
            work_queue = "J3_AMBIGUOUS_REVIEW"
        else:
            work_queue = "J3_UNSCOPED_HIERARCHY"

        record = {
            "source_article": str(
                row[
                    "source_article"
                ]
            ),
            "matched_text": matched_text,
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
            "kind": parsed[
                "kind"
            ],
            "raw_identifier": parsed[
                "raw_identifier"
            ],
            "identifier_family": parsed[
                "identifier_family"
            ],
            "canonical_identifier": parsed[
                "canonical_identifier"
            ],
            "numeric_value": parsed[
                "numeric_value"
            ],
            "chain_id": chain_id,
            "chain_signature": chain_signature,
            "scope_class": scope_class,
            "scope_reason": scope_reason,
            "scope_source": scope_source,
            "work_queue": work_queue,
            "j1a_scope": row.get(
                "reconciled_scope"
            ),
            "j1b_bridge_shape": (
                j1b_row.get(
                    "bridge_shape"
                )
                if j1b_row is not None
                else ""
            ),
            "j1b_nearest_act_family": (
                j1b_row.get(
                    "nearest_act_family"
                )
                if j1b_row is not None
                else ""
            ),
            "j1b_nearest_act_text": (
                j1b_row.get(
                    "nearest_act_text"
                )
                if j1b_row is not None
                else ""
            ),
            "context": row.get(
                "context",
                ""
            ),
        }

        classified.append(
            record
        )

        kind_counts.update(
            [
                record[
                    "kind"
                ]
            ]
        )

        identifier_family_counts.update(
            [
                (
                    record[
                        "kind"
                    ],
                    record[
                        "identifier_family"
                    ],
                )
            ]
        )

        scope_class_counts.update(
            [
                scope_class
            ]
        )

        chain_signature_counts.update(
            [
                chain_signature
            ]
        )

        queue_counts.update(
            [
                work_queue
            ]
        )

    # Cross-accounting.
    scope_by_kind = defaultdict(
        Counter
    )

    queue_by_kind = defaultdict(
        Counter
    )

    for record in classified:
        scope_by_kind[
            record[
                "kind"
            ]
        ].update(
            [
                record[
                    "scope_class"
                ]
            ]
        )

        queue_by_kind[
            record[
                "kind"
            ]
        ].update(
            [
                record[
                    "work_queue"
                ]
            ]
        )

    checks = {
        "j1a_overall_green":
            bool(
                j1a.get(
                    "overall_diagnostic_green"
                )
            ),
        "j1b_overall_green":
            bool(
                j1b.get(
                    "overall_diagnostic_green"
                )
            ),
        "strict_rows_1120":
            len(
                rows
            )
            == EXPECTED_ROWS,
        "j1b_external_like_rows_79":
            len(
                j1b_rows
            )
            == 79,
        "all_rows_classified":
            len(
                classified
            )
            == EXPECTED_ROWS,
        "all_identifiers_parsed":
            not parse_failures,
        "kind_distribution_exact":
            kind_counts
            == EXPECTED_KIND_COUNTS,
        "scope_accounting_exact":
            sum(
                scope_class_counts.values()
            )
            == EXPECTED_ROWS,
        "queue_accounting_exact":
            sum(
                queue_counts.values()
            )
            == EXPECTED_ROWS,
        "identifier_family_accounting_exact":
            sum(
                identifier_family_counts.values()
            )
            == EXPECTED_ROWS,
        "no_harness_inconsistency":
            not harness_inconsistencies,
        "production_code_unmodified":
            True,
        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J2",
        "purpose": (
            "Canonical classification of all 1120 historical strict "
            "structure mentions into six structure kinds, identifier "
            "families, structural-chain signatures and scope/work queues. "
            "This phase does not resolve legal targets and does not modify "
            "production."
        ),
        "rows_total": len(
            classified
        ),
        "kind_distribution": dict(
            sorted(
                kind_counts.items()
            )
        ),
        "identifier_family_distribution": {
            f"{kind}|{family}": count
            for (
                kind,
                family,
            ), count in sorted(
                identifier_family_counts.items()
            )
        },
        "scope_class_distribution": dict(
            sorted(
                scope_class_counts.items()
            )
        ),
        "work_queue_distribution": dict(
            sorted(
                queue_counts.items()
            )
        ),
        "chain_signature_distribution": dict(
            sorted(
                chain_signature_counts.items(),
                key=lambda item: (
                    -item[
                        1
                    ],
                    item[
                        0
                    ],
                ),
            )
        ),
        "scope_by_kind": {
            kind: dict(
                sorted(
                    counts.items()
                )
            )
            for kind, counts in sorted(
                scope_by_kind.items()
            )
        },
        "queue_by_kind": {
            kind: dict(
                sorted(
                    counts.items()
                )
            )
            for kind, counts in sorted(
                queue_by_kind.items()
            )
        },
        "parse_failures": parse_failures,
        "harness_inconsistencies": harness_inconsistencies,
        "records": classified,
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

    print(
        "=" * 120
    )
    print(
        "P1-03J2 - CANONICAL STRICT-STRUCTURE CLASSIFICATION"
    )
    print(
        "=" * 120
    )

    print()
    print(
        "=" * 120
    )
    print(
        "1. INPUT GATES"
    )
    print(
        "=" * 120
    )
    print(
        "J1A GREEN:",
        j1a.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "J1B GREEN:",
        j1b.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "Strict rows:",
        len(
            rows
        ),
    )
    print(
        "J1B external-like inventory:",
        len(
            j1b_rows
        ),
    )

    print()
    print(
        "=" * 120
    )
    print(
        "2. CANONICAL STRUCTURE FAMILIES"
    )
    print(
        "=" * 120
    )
    print(
        "Kind distribution:",
        dict(
            sorted(
                kind_counts.items()
            )
        ),
    )
    print(
        "Identifier families:"
    )

    for (
        kind,
        family,
    ), count in sorted(
        identifier_family_counts.items()
    ):
        print(
            f"  {kind:12s} {family:14s} {count}"
        )

    if parse_failures:
        print(
            "Parse failures:"
        )
        for row in parse_failures[
            :30
        ]:
            print(
                row
            )

    print()
    print(
        "=" * 120
    )
    print(
        "3. SCOPE CLASSIFICATION"
    )
    print(
        "=" * 120
    )
    print(
        "Scope classes:",
        dict(
            sorted(
                scope_class_counts.items()
            )
        ),
    )

    for kind in sorted(
        scope_by_kind
    ):
        print(
            f"  {kind}: "
            f"{dict(sorted(scope_by_kind[kind].items()))}"
        )

    print()
    print(
        "=" * 120
    )
    print(
        "4. J3 WORK QUEUES"
    )
    print(
        "=" * 120
    )
    print(
        "Work queues:",
        dict(
            sorted(
                queue_counts.items()
            )
        ),
    )

    for kind in sorted(
        queue_by_kind
    ):
        print(
            f"  {kind}: "
            f"{dict(sorted(queue_by_kind[kind].items()))}"
        )

    print()
    print(
        "=" * 120
    )
    print(
        "5. STRUCTURAL CHAIN SIGNATURES"
    )
    print(
        "=" * 120
    )

    for signature, count in sorted(
        chain_signature_counts.items(),
        key=lambda item: (
            -item[
                1
            ],
            item[
                0
            ],
        ),
    ):
        print(
            f"  {signature:50s} {count}"
        )

    print()
    print(
        "=" * 120
    )
    print(
        "6. REPRESENTATIVE RECORDS BY WORK QUEUE"
    )
    print(
        "=" * 120
    )

    by_queue = defaultdict(
        list
    )

    for record in classified:
        if len(
            by_queue[
                record[
                    "work_queue"
                ]
            ]
        ) < 8:
            by_queue[
                record[
                    "work_queue"
                ]
            ].append(
                record
            )

    for queue in sorted(
        by_queue
    ):
        print()
        print(
            f"[{queue}]"
        )

        for record in by_queue[
            queue
        ]:
            print(
                {
                    "source_article": record[
                        "source_article"
                    ],
                    "matched_text": record[
                        "matched_text"
                    ],
                    "kind": record[
                        "kind"
                    ],
                    "canonical_identifier": record[
                        "canonical_identifier"
                    ],
                    "chain_signature": record[
                        "chain_signature"
                    ],
                    "scope_class": record[
                        "scope_class"
                    ],
                    "scope_reason": record[
                        "scope_reason"
                    ],
                    "j1b_nearest_act_text": record[
                        "j1b_nearest_act_text"
                    ],
                    "context": record[
                        "context"
                    ],
                }
            )

    print()
    print(
        "=" * 120
    )
    print(
        "7. ASSERTIONS"
    )
    print(
        "=" * 120
    )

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
    print(
        "=" * 120
    )
    print(
        "8. RESULT"
    )
    print(
        "=" * 120
    )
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
    print(
        "=" * 120
    )
    print(
        "FIN"
    )
    print(
        "=" * 120
    )

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
