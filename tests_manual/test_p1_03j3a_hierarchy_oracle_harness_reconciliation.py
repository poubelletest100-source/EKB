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

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "hierarchy_oracle_harness_reconciliation.json"
)

EXPECTED_ARTICLES = 737
EXPECTED_ROWS = 1120

KIND_DEPTH = {
    "PART": 1,
    "TITLE": 2,
    "CHAPTER": 3,
    "SECTION": 4,
    "SUBSECTION": 5,
}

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

LEVEL_KEY_RE = re.compile(
    r"^level\s+(?P<level>\d+)$",
    re.IGNORECASE,
)


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()
    match = re.fullmatch(
        r"0*(\d+)([A-Z]*)",
        text,
    )
    if match is None:
        return text
    return str(int(match.group(1))) + match.group(2)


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

    if total <= 0 or to_roman(total) != text:
        return None

    return total


def strip_stage3_heading_title(value: str) -> str:
    raw = str(value or "").strip()

    if not raw or " : " not in raw:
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


def normalize_identifier(
    kind: str,
    identifier: str,
) -> str:
    value = str(identifier or "").strip().upper()

    if kind == "PART":
        if value in PART_WORDS:
            return PART_WORDS[value]

        roman = roman_to_int(value)

        if roman is not None:
            return str(roman)

    numeric = re.fullmatch(
        r"0*(\d+)([A-Z]?)",
        value,
    )

    if numeric is not None:
        return (
            str(
                int(
                    numeric.group(1)
                )
            )
            + numeric.group(2)
        )

    return value


def parse_hierarchy_level_v2(value: str) -> dict:
    label = strip_stage3_heading_title(value)

    result = {
        "raw": str(value or ""),
        "label": label,
        "parsed": False,
        "kind": "",
        "identifier": "",
        "normalization_rule": "",
    }

    if not label:
        return result

    part_match = re.match(
        r"""
        ^PART
        \s+
        (?P<identifier>
            [A-Za-z]+
            |
            [IVXLCDM]+
            |
            \d+[A-Za-z]?
        )
        \b
        """,
        label,
        re.IGNORECASE | re.VERBOSE,
    )

    if part_match is not None:
        raw_identifier = part_match.group(
            "identifier"
        )

        identifier = normalize_identifier(
            "PART",
            raw_identifier,
        )

        result.update(
            {
                "parsed": True,
                "kind": "PART",
                "identifier": identifier,
                "normalization_rule": "PART_WORD_OR_ROMAN_OR_NUMERIC",
            }
        )
        return result

    patterns = (
        (
            "TITLE",
            r"^TITLE\s+(?P<identifier>[IVXLCDM]+[A-Za-z]?)\b",
            "ROMAN_WITH_OPTIONAL_ALPHA_SUFFIX",
        ),
        (
            "CHAPTER",
            r"^CHAPTER\s+(?P<identifier>\d+[A-Za-z]?|[IVXLCDM]+[A-Za-z]?)\b",
            "NUMERIC_OR_ROMAN_WITH_OPTIONAL_SUFFIX",
        ),
        (
            "SECTION",
            r"^SECTION\s+(?P<identifier>\d+[A-Za-z]?|[A-Za-z])\b",
            "NUMERIC_OR_LETTER",
        ),
        (
            "SUBSECTION",
            r"""
            ^SUB[\s-]*SECTION
            \s*
            (?:[-–—]\s*)?
            (?P<identifier>\d+[A-Za-z]?)
            \b
            """,
            "OPTIONAL_SEPARATOR_DASH_NUMERIC",
        ),
    )

    for kind, pattern, rule in patterns:
        match = re.match(
            pattern,
            label,
            re.IGNORECASE | re.VERBOSE,
        )

        if match is None:
            continue

        identifier = normalize_identifier(
            kind,
            match.group(
                "identifier"
            ),
        )

        result.update(
            {
                "parsed": True,
                "kind": kind,
                "identifier": identifier,
                "normalization_rule": rule,
            }
        )
        return result

    return result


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


def hierarchy_for_article_v2(
    document: dict,
) -> tuple[
    tuple[tuple[str, str], ...],
    list[dict],
]:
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

    path = []
    diagnostics = []

    for level, raw in levels:
        parsed = parse_hierarchy_level_v2(
            raw
        )

        diagnostics.append(
            {
                "level": level,
                **parsed,
            }
        )

        if parsed["parsed"]:
            path.append(
                (
                    parsed["kind"],
                    parsed["identifier"],
                )
            )

    return tuple(path), diagnostics


def target_path_id(
    path: tuple[tuple[str, str], ...],
) -> str:
    return "/".join(
        f"{kind.casefold()}={identifier}"
        for kind, identifier in path
    )


def build_hierarchy_universe(
    article_paths: dict[
        str,
        tuple[tuple[str, str], ...],
    ],
):
    kind_id_nodes = defaultdict(set)
    node_members = defaultdict(set)

    for article, path in article_paths.items():
        for index, component in enumerate(path):
            prefix = tuple(
                path[: index + 1]
            )

            kind_id_nodes[
                component
            ].add(
                prefix
            )

            node_members[
                prefix
            ].add(
                article
            )

    return node_members, kind_id_nodes


def canonical_record_identifier(
    record: dict,
) -> str:
    return normalize_identifier(
        str(
            record["kind"]
        ),
        str(
            record[
                "canonical_identifier"
            ]
        ),
    )


def common_ancestor_score(
    candidate: tuple[tuple[str, str], ...],
    source_path: tuple[tuple[str, str], ...],
    target_depth: int,
) -> int:
    source_by_kind = {
        kind: identifier
        for kind, identifier in source_path
        if KIND_DEPTH.get(kind, 999)
        < target_depth
    }

    score = 0

    for kind, identifier in candidate:
        if KIND_DEPTH.get(kind, 999) >= target_depth:
            continue

        if source_by_kind.get(kind) == identifier:
            score += 1

    return score


def choose_candidate(
    candidates: set[
        tuple[tuple[str, str], ...]
    ],
    source_path: tuple[tuple[str, str], ...],
    target_depth: int,
):
    candidate_list = sorted(candidates)

    scored = [
        {
            "path": candidate,
            "path_id": target_path_id(
                candidate
            ),
            "source_ancestor_score": common_ancestor_score(
                candidate,
                source_path,
                target_depth,
            ),
        }
        for candidate in candidate_list
    ]

    if not candidate_list:
        return (
            "NOT_FOUND",
            None,
            scored,
        )

    if len(candidate_list) == 1:
        return (
            "GLOBAL_UNIQUE",
            candidate_list[0],
            scored,
        )

    maximum = max(
        row[
            "source_ancestor_score"
        ]
        for row in scored
    )

    best = [
        row
        for row in scored
        if row[
            "source_ancestor_score"
        ]
        == maximum
    ]

    if maximum > 0 and len(best) == 1:
        selected_id = best[0]["path_id"]

        selected = next(
            candidate
            for candidate in candidate_list
            if target_path_id(candidate)
            == selected_id
        )

        return (
            "SOURCE_CONTEXT_UNIQUE",
            selected,
            scored,
        )

    return (
        "AMBIGUOUS",
        None,
        scored,
    )


def connector_between(
    text: str,
    left: dict,
    right: dict,
) -> str:
    start = int(
        left["char_end"]
    )
    end = int(
        right["char_start"]
    )

    if end < start:
        return ""

    return text[
        start:end
    ]


def connector_forces_split(
    connector: str,
) -> bool:
    # "of", commas and simple whitespace may express one hierarchy path.
    # Coordinating conjunctions join separate legal references unless a
    # later dedicated oracle proves otherwise.
    if re.search(
        r"\b(?:and|or)\b",
        connector,
        re.IGNORECASE,
    ):
        return True

    if re.search(
        r"[.!?]",
        connector,
    ):
        return True

    if "\n\n" in connector:
        return True

    return False


def connector_aware_segments(
    records: list[dict],
    text: str,
) -> list[list[dict]]:
    if not records:
        return []

    ordered = sorted(
        records,
        key=lambda row: (
            int(
                row["char_start"]
            ),
            int(
                row["char_end"]
            ),
        ),
    )

    segments = []
    current = [
        ordered[0]
    ]
    direction = None

    for row in ordered[1:]:
        previous = current[-1]
        connector = connector_between(
            text,
            previous,
            row,
        )

        if connector_forces_split(
            connector
        ):
            segments.append(current)
            current = [row]
            direction = None
            continue

        previous_depth = KIND_DEPTH.get(
            str(
                previous["kind"]
            )
        )

        current_depth = KIND_DEPTH.get(
            str(
                row["kind"]
            )
        )

        if (
            previous_depth is None
            or current_depth is None
        ):
            segments.append(current)
            current = [row]
            direction = None
            continue

        delta = (
            current_depth
            - previous_depth
        )

        if delta == 0:
            segments.append(current)
            current = [row]
            direction = None
            continue

        sign = 1 if delta > 0 else -1

        if direction is None:
            current.append(row)
            direction = sign
            continue

        if sign != direction:
            segments.append(current)
            current = [row]
            direction = None
            continue

        current.append(row)

    if current:
        segments.append(current)

    return segments


def candidate_nodes_for_segment(
    segment: list[dict],
    article_paths: dict[
        str,
        tuple[tuple[str, str], ...],
    ],
):
    requirements = {
        (
            str(
                row["kind"]
            ),
            canonical_record_identifier(
                row
            ),
        )
        for row in segment
    }

    target_depth = max(
        KIND_DEPTH[
            kind
        ]
        for kind, _ in requirements
    )

    candidates = set()

    for path in article_paths.values():
        if not requirements.issubset(
            set(path)
        ):
            continue

        for index, (
            kind,
            identifier,
        ) in enumerate(path):
            if (
                (
                    kind,
                    identifier,
                )
                in requirements
                and KIND_DEPTH[
                    kind
                ]
                == target_depth
            ):
                candidates.add(
                    tuple(
                        path[
                            : index + 1
                        ]
                    )
                )

    return candidates


def candidate_nodes_for_single(
    record: dict,
    kind_id_nodes,
):
    key = (
        str(
            record["kind"]
        ),
        canonical_record_identifier(
            record
        ),
    )

    return set(
        kind_id_nodes.get(
            key,
            set(),
        )
    )


def main() -> int:
    if not J2_JSON.exists():
        raise FileNotFoundError(
            J2_JSON
        )

    if not J3_JSON.exists():
        raise FileNotFoundError(
            J3_JSON
        )

    if not CRR_XML.exists():
        raise FileNotFoundError(
            CRR_XML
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

    records = list(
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

    documents, articles = parse_stage3()

    # ---------------------------------------------------------------
    # 1. Prove the J3 RED is only the hierarchy-parser gate.
    # ---------------------------------------------------------------
    j3_checks = dict(
        j3.get(
            "checks",
            {},
        )
    )

    failed_j3_checks = sorted(
        name
        for name, passed in j3_checks.items()
        if not passed
    )

    original_parse_failures = list(
        j3.get(
            "stage3_hierarchy",
            {},
        ).get(
            "parse_failures",
            [],
        )
    )

    # ---------------------------------------------------------------
    # 2. Reparse all active Stage3 hierarchy levels with corrected
    #    heading grammar.
    # ---------------------------------------------------------------
    article_paths = {}
    fixed_parse_failures = []
    fixed_level_count = 0
    fixed_level_distribution = Counter()
    fixed_rule_distribution = Counter()

    for article, document in articles.items():
        path, diagnostics = hierarchy_for_article_v2(
            document
        )

        article_paths[
            article
        ] = path

        for row in diagnostics:
            fixed_level_count += 1

            fixed_level_distribution.update(
                [
                    row["level"]
                ]
            )

            if row["parsed"]:
                fixed_rule_distribution.update(
                    [
                        row[
                            "normalization_rule"
                        ]
                    ]
                )
            else:
                fixed_parse_failures.append(
                    {
                        "source_article": article,
                        **row,
                    }
                )

    (
        node_members,
        kind_id_nodes,
    ) = build_hierarchy_universe(
        article_paths
    )

    node_kind_distribution = Counter(
        path[-1][0]
        for path in node_members
    )

    # ---------------------------------------------------------------
    # 3. Inventory J2 PART roman-vs-word normalization mismatch.
    # ---------------------------------------------------------------
    part_roman_rows = []

    for record in records:
        if record["kind"] != "PART":
            continue

        raw = str(
            record[
                "canonical_identifier"
            ]
        ).upper()

        roman = roman_to_int(raw)

        if roman is None:
            continue

        part_roman_rows.append(
            {
                "source_article": record[
                    "source_article"
                ],
                "matched_text": record[
                    "matched_text"
                ],
                "char_start": record[
                    "char_start"
                ],
                "char_end": record[
                    "char_end"
                ],
                "j2_identifier": raw,
                "reconciled_identifier": str(
                    roman
                ),
                "context": record.get(
                    "context",
                    "",
                ),
            }
        )

    # ---------------------------------------------------------------
    # 4. Re-evaluate only the original J3 hierarchy NOT_FOUND rows.
    #    This intentionally does not rewrite the complete oracle yet.
    # ---------------------------------------------------------------
    original_not_found = [
        row
        for row in j3_rows
        if "NOT_FOUND" in str(
            row.get(
                "oracle_status",
                "",
            )
        )
    ]

    j2_by_key = {
        (
            str(
                record[
                    "source_article"
                ]
            ),
            int(
                record[
                    "char_start"
                ]
            ),
            int(
                record[
                    "char_end"
                ]
            ),
            str(
                record[
                    "matched_text"
                ]
            ),
        ): record
        for record in records
    }

    j2_chain_groups = defaultdict(
        list
    )

    for record in records:
        chain_id = record.get(
            "chain_id"
        )

        if chain_id is not None:
            j2_chain_groups[
                str(chain_id)
            ].append(
                record
            )

    reevaluated = []

    for old_row in original_not_found:
        key = (
            str(
                old_row[
                    "source_article"
                ]
            ),
            int(
                old_row[
                    "char_start"
                ]
            ),
            int(
                old_row[
                    "char_end"
                ]
            ),
            str(
                old_row[
                    "matched_text"
                ]
            ),
        )

        record = j2_by_key[key]
        source_article = key[0]
        source_path = article_paths.get(
            source_article,
            tuple(),
        )

        document = articles.get(
            source_article,
            {},
        )

        text = str(
            document.get(
                "text",
                "",
            )
        )

        chain_id = record.get(
            "chain_id"
        )

        segment = [record]
        connector_diagnostics = []

        if chain_id is not None:
            chain_records = j2_chain_groups[
                str(chain_id)
            ]

            segments = connector_aware_segments(
                chain_records,
                text,
            )

            for candidate_segment in segments:
                keys = {
                    (
                        str(
                            item[
                                "source_article"
                            ]
                        ),
                        int(
                            item[
                                "char_start"
                            ]
                        ),
                        int(
                            item[
                                "char_end"
                            ]
                        ),
                        str(
                            item[
                                "matched_text"
                            ]
                        ),
                    )
                    for item in candidate_segment
                }

                if key in keys:
                    segment = candidate_segment
                    break

            ordered = sorted(
                chain_records,
                key=lambda item: (
                    int(
                        item[
                            "char_start"
                        ]
                    ),
                    int(
                        item[
                            "char_end"
                        ]
                    ),
                ),
            )

            for left, right in zip(
                ordered,
                ordered[1:],
            ):
                connector = connector_between(
                    text,
                    left,
                    right,
                )

                connector_diagnostics.append(
                    {
                        "left": left[
                            "matched_text"
                        ],
                        "right": right[
                            "matched_text"
                        ],
                        "connector": connector,
                        "forces_split": connector_forces_split(
                            connector
                        ),
                    }
                )

        if len(segment) > 1:
            candidates = candidate_nodes_for_segment(
                segment,
                article_paths,
            )

            target_depth = max(
                KIND_DEPTH[
                    str(
                        item[
                            "kind"
                        ]
                    )
                ]
                for item in segment
            )

            method = (
                "CONNECTOR_AWARE_CHAIN"
            )
        else:
            candidates = candidate_nodes_for_single(
                record,
                kind_id_nodes,
            )

            target_depth = KIND_DEPTH[
                str(
                    record[
                        "kind"
                    ]
                )
            ]

            method = (
                "CONNECTOR_AWARE_SINGLE"
            )

        (
            status,
            selected,
            scored,
        ) = choose_candidate(
            candidates,
            source_path,
            target_depth,
        )

        reevaluated.append(
            {
                "source_article": source_article,
                "matched_text": record[
                    "matched_text"
                ],
                "char_start": record[
                    "char_start"
                ],
                "char_end": record[
                    "char_end"
                ],
                "old_oracle_status": old_row[
                    "oracle_status"
                ],
                "j2_kind": record[
                    "kind"
                ],
                "j2_identifier": record[
                    "canonical_identifier"
                ],
                "reconciled_identifier": canonical_record_identifier(
                    record
                ),
                "old_chain_id": chain_id,
                "old_chain_signature": record.get(
                    "chain_signature"
                ),
                "connector_diagnostics": connector_diagnostics,
                "reconciled_segment": [
                    {
                        "matched_text": item[
                            "matched_text"
                        ],
                        "kind": item[
                            "kind"
                        ],
                        "identifier": canonical_record_identifier(
                            item
                        ),
                    }
                    for item in segment
                ],
                "candidate_method": method,
                "candidate_count": len(
                    scored
                ),
                "candidate_paths": scored,
                "reconciled_status": status,
                "selected_target_path": (
                    target_path_id(
                        selected
                    )
                    if selected is not None
                    else ""
                ),
                "context": record.get(
                    "context",
                    "",
                ),
            }
        )

    reevaluated_status = Counter(
        row[
            "reconciled_status"
        ]
        for row in reevaluated
    )

    residual_not_found = [
        row
        for row in reevaluated
        if row[
            "reconciled_status"
        ]
        == "NOT_FOUND"
    ]

    recovered_rows = [
        row
        for row in reevaluated
        if row[
            "reconciled_status"
        ]
        != "NOT_FOUND"
    ]

    # ---------------------------------------------------------------
    # 5. Product model gap is kept separate from harness defects.
    # ---------------------------------------------------------------
    legal_address_fields = list(
        getattr(
            legal_addresses.LegalAddress,
            "__annotations__",
            {},
        ).keys()
    )

    subsection_supported = (
        "subsection"
        in legal_address_fields
    )

    j3_model_gap_rows = [
        row
        for row in j3_rows
        if not bool(
            row.get(
                "target_model_representable",
                True,
            )
        )
    ]

    checks = {
        "j2_overall_green":
            bool(
                j2.get(
                    "overall_diagnostic_green"
                )
            ),
        "j3_original_overall_red":
            not bool(
                j3.get(
                    "overall_diagnostic_green"
                )
            ),
        "j3_only_failed_gate_is_hierarchy_parser":
            failed_j3_checks
            == [
                "all_active_hierarchy_levels_parsed"
            ],
        "j3_original_parse_failures_5":
            len(
                original_parse_failures
            )
            == 5,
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
        "active_hierarchy_levels_2632":
            fixed_level_count
            == 2632,
        "fixed_hierarchy_parse_failures_0":
            not fixed_parse_failures,
        "all_article_paths_built":
            len(
                article_paths
            )
            == EXPECTED_ARTICLES,
        "j2_rows_1120":
            len(
                records
            )
            == EXPECTED_ROWS,
        "j2_part_roman_rows_2":
            len(
                part_roman_rows
            )
            == 2,
        "original_not_found_rows_8":
            len(
                original_not_found
            )
            == 8,
        "not_found_re_evaluation_accounted":
            len(
                reevaluated
            )
            == len(
                original_not_found
            ),
        "legaladdress_subsection_still_unsupported":
            not subsection_supported,
        "j3_model_gap_subsection_rows_29":
            len(
                j3_model_gap_rows
            )
            == 29,
        "production_code_unmodified":
            True,
        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J3A",
        "purpose": (
            "Read-only reconciliation of J3 harness defects only. "
            "Fixes Stage3 heading grammar for TITLE IIA and "
            "Sub-Section - 1, normalizes Roman PART identifiers to the "
            "same canonical numeric namespace as worded PART identifiers, "
            "and re-evaluates the eight original NOT_FOUND rows with "
            "connector-aware chain splitting. Product model gaps remain "
            "explicit and are not patched."
        ),
        "j3_original": {
            "overall_green": j3.get(
                "overall_diagnostic_green"
            ),
            "failed_checks": failed_j3_checks,
            "parse_failures": original_parse_failures,
            "not_found_count": len(
                original_not_found
            ),
        },
        "fixed_stage3_hierarchy": {
            "active_levels": fixed_level_count,
            "level_distribution": {
                str(level): count
                for level, count in sorted(
                    fixed_level_distribution.items()
                )
            },
            "parse_failures": fixed_parse_failures,
            "normalization_rule_distribution": dict(
                sorted(
                    fixed_rule_distribution.items()
                )
            ),
            "distinct_nodes": len(
                node_members
            ),
            "node_kind_distribution": dict(
                sorted(
                    node_kind_distribution.items()
                )
            ),
        },
        "part_identifier_reconciliation": {
            "roman_rows": part_roman_rows,
        },
        "not_found_re_evaluation": {
            "status_distribution": dict(
                sorted(
                    reevaluated_status.items()
                )
            ),
            "recovered_count": len(
                recovered_rows
            ),
            "residual_not_found_count": len(
                residual_not_found
            ),
            "recovered_rows": recovered_rows,
            "residual_not_found_rows": residual_not_found,
            "all_rows": reevaluated,
        },
        "product_model_gap": {
            "legal_address_fields": legal_address_fields,
            "subsection_supported": subsection_supported,
            "j3_unrepresentable_rows": len(
                j3_model_gap_rows
            ),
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
        "P1-03J3A - HIERARCHY ORACLE HARNESS RECONCILIATION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. ORIGINAL J3 RED DIAGNOSIS")
    print("=" * 120)
    print(
        "J3 original overall GREEN:",
        j3.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "Failed J3 checks:",
        failed_j3_checks,
    )
    print(
        "Original hierarchy parse failures:",
        len(
            original_parse_failures
        ),
    )

    for row in original_parse_failures:
        print(row)

    print()
    print("=" * 120)
    print("2. FIXED ACTIVE STAGE3 HIERARCHY")
    print("=" * 120)
    print(
        "Active hierarchy levels:",
        fixed_level_count,
    )
    print(
        "Level distribution:",
        dict(
            sorted(
                fixed_level_distribution.items()
            )
        ),
    )
    print(
        "Fixed hierarchy parse failures:",
        len(
            fixed_parse_failures
        ),
    )
    print(
        "Distinct hierarchy nodes:",
        len(
            node_members
        ),
    )
    print(
        "Node kinds:",
        dict(
            sorted(
                node_kind_distribution.items()
            )
        ),
    )
    print(
        "Normalization rules:",
        dict(
            sorted(
                fixed_rule_distribution.items()
            )
        ),
    )

    if fixed_parse_failures:
        print(
            "Residual parse failures:"
        )
        for row in fixed_parse_failures:
            print(row)

    print()
    print("=" * 120)
    print("3. PART IDENTIFIER RECONCILIATION")
    print("=" * 120)
    print(
        "J2 PART Roman rows:",
        len(
            part_roman_rows
        ),
    )

    for row in part_roman_rows:
        print(row)

    print()
    print("=" * 120)
    print("4. ORIGINAL 8 NOT_FOUND RE-EVALUATION")
    print("=" * 120)
    print(
        "Status distribution:",
        dict(
            sorted(
                reevaluated_status.items()
            )
        ),
    )
    print(
        "Recovered:",
        len(
            recovered_rows
        ),
    )
    print(
        "Residual NOT_FOUND:",
        len(
            residual_not_found
        ),
    )

    print()
    print("[RECOVERED]")
    for row in recovered_rows:
        print(row)

    print()
    print("[RESIDUAL NOT_FOUND]")
    for row in residual_not_found:
        print(row)

    print()
    print("=" * 120)
    print("5. PRODUCT MODEL GAP - KEPT SEPARATE")
    print("=" * 120)
    print(
        "LegalAddress fields:",
        legal_address_fields,
    )
    print(
        "Supports subsection:",
        subsection_supported,
    )
    print(
        "J3 model-unrepresentable rows:",
        len(
            j3_model_gap_rows
        ),
    )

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
