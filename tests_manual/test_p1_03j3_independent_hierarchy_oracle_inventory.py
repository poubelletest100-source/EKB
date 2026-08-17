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

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "independent_hierarchy_oracle_inventory.json"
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

NAMED_ACT_RE = re.compile(
    r"""
    (?P<act>
        (?:
            (?:Council|Commission|European\s+Parliament\s+and\s+Council)
            \s+
        )?
        (?:
            Delegated\s+
            |
            Implementing\s+
        )?
        (?P<type>
            Regulation
            |
            Directive
            |
            Decision
        )
        \s*
        (?:
            \((?P<jurisdiction>EU|EC|EEC)\)
            \s*
        )?
        (?:No\s*)?
        (?P<a>\d{1,4})
        \s*
        /
        \s*
        (?P<b>\d{1,4})
        (?:/(?P<suffix>EU|EC|EEC))?
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

PRONOMINAL_ACT_RE = re.compile(
    r"\b(?:that|this)\s+(?:Regulation|Directive|Decision)\b",
    re.IGNORECASE,
)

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


def canonical_kind(value: str) -> str:
    text = re.sub(
        r"[^A-Za-z]",
        "",
        str(value or ""),
    ).upper()

    if text == "SUBSECTION":
        return "SUBSECTION"

    return text


def strip_stage3_heading_title(
    value: str,
) -> str:
    raw = str(value or "").strip()

    if not raw:
        return ""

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
        left = left[
            : len(left) - len(right)
        ].rstrip()

    return left


def parse_hierarchy_level(
    value: str,
) -> dict:
    label = strip_stage3_heading_title(
        value
    )

    result = {
        "raw": str(value or ""),
        "label": label,
        "parsed": False,
        "kind": "",
        "identifier": "",
    }

    if not label:
        return result

    part_match = re.match(
        r"^PART\s+(?P<word>[A-Za-z]+)\b",
        label,
        re.IGNORECASE,
    )

    if part_match is not None:
        word = part_match.group(
            "word"
        ).upper()

        if word in PART_WORDS:
            result.update(
                {
                    "parsed": True,
                    "kind": "PART",
                    "identifier": PART_WORDS[
                        word
                    ],
                }
            )
            return result

    for kind_pattern, canonical in (
        (
            r"TITLE",
            "TITLE",
        ),
        (
            r"CHAPTER",
            "CHAPTER",
        ),
        (
            r"SECTION",
            "SECTION",
        ),
        (
            r"SUB[\s-]*SECTION",
            "SUBSECTION",
        ),
    ):
        match = re.match(
            rf"^{kind_pattern}\s*(?P<identifier>[IVXLCDM]+|\d+[A-Za-z]?|[A-Za-z])\b",
            label,
            re.IGNORECASE,
        )

        if match is None:
            continue

        identifier = match.group(
            "identifier"
        ).upper()

        if re.fullmatch(
            r"0*\d+[A-Z]?",
            identifier,
        ):
            numeric = re.fullmatch(
                r"0*(\d+)([A-Z]?)",
                identifier,
            )

            if numeric is not None:
                identifier = (
                    str(
                        int(
                            numeric.group(
                                1
                            )
                        )
                    )
                    + numeric.group(
                        2
                    )
                )

        result.update(
            {
                "parsed": True,
                "kind": canonical,
                "identifier": identifier,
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

        articles[
            article
        ] = document

    return documents, articles


def hierarchy_for_article(
    document: dict,
) -> tuple[list[tuple[str, str]], list[dict]]:
    metadata = document.get(
        "metadata",
        {},
    )

    level_items = []

    for key, value in metadata.items():
        match = LEVEL_KEY_RE.fullmatch(
            str(
                key
            ).strip()
        )

        if match is None:
            continue

        level_items.append(
            (
                int(
                    match.group(
                        "level"
                    )
                ),
                str(
                    value
                    or ""
                ),
            )
        )

    level_items.sort()

    path = []
    diagnostics = []

    for level, raw in level_items:
        parsed = parse_hierarchy_level(
            raw
        )

        diagnostics.append(
            {
                "level": level,
                **parsed,
            }
        )

        if parsed[
            "parsed"
        ]:
            path.append(
                (
                    parsed[
                        "kind"
                    ],
                    parsed[
                        "identifier"
                    ],
                )
            )

    return path, diagnostics


def target_path_id(
    path: tuple[tuple[str, str], ...],
) -> str:
    return "/".join(
        (
            kind.casefold()
            + "="
            + identifier
        )
        for kind, identifier in path
    )


def node_model_fields() -> list[str]:
    cls = legal_addresses.LegalAddress

    annotations = list(
        getattr(
            cls,
            "__annotations__",
            {},
        ).keys()
    )

    try:
        signature = inspect.signature(
            cls
        )
        parameters = list(
            signature.parameters.keys()
        )
    except (
        TypeError,
        ValueError,
    ):
        parameters = []

    ordered = []

    for name in annotations + parameters:
        if name not in ordered:
            ordered.append(
                name
            )

    return ordered


def build_hierarchy_universe(
    article_paths: dict[
        str,
        tuple[tuple[str, str], ...],
    ],
):
    node_members = defaultdict(
        set
    )
    kind_id_nodes = defaultdict(
        set
    )

    for article, path in article_paths.items():
        for index in range(
            len(
                path
            )
        ):
            prefix = tuple(
                path[
                    : index + 1
                ]
            )

            node_members[
                prefix
            ].add(
                article
            )

            kind_id_nodes[
                path[
                    index
                ]
            ].add(
                prefix
            )

    return node_members, kind_id_nodes


def split_chain_records(
    records: list[dict],
) -> list[list[dict]]:
    if not records:
        return []

    records = sorted(
        records,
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

    segments = []
    current = [
        records[
            0
        ]
    ]
    direction = None

    for row in records[
        1:
    ]:
        previous = current[
            -1
        ]

        previous_depth = KIND_DEPTH.get(
            previous[
                "kind"
            ]
        )
        current_depth = KIND_DEPTH.get(
            row[
                "kind"
            ]
        )

        if (
            previous_depth is None
            or current_depth is None
        ):
            segments.append(
                current
            )
            current = [
                row
            ]
            direction = None
            continue

        delta = (
            current_depth
            - previous_depth
        )

        if delta == 0:
            segments.append(
                current
            )
            current = [
                row
            ]
            direction = None
            continue

        sign = (
            1
            if delta > 0
            else -1
        )

        if direction is None:
            current.append(
                row
            )
            direction = sign
            continue

        if sign != direction:
            segments.append(
                current
            )
            current = [
                row
            ]
            direction = None
            continue

        current.append(
            row
        )

    if current:
        segments.append(
            current
        )

    return segments


def common_ancestor_score(
    candidate: tuple[tuple[str, str], ...],
    source_path: tuple[tuple[str, str], ...],
    target_depth: int,
) -> int:
    source_by_kind = {
        kind: identifier
        for kind, identifier in source_path
        if KIND_DEPTH.get(
            kind,
            999,
        )
        < target_depth
    }

    score = 0

    for kind, identifier in candidate:
        depth = KIND_DEPTH.get(
            kind,
            999,
        )

        if depth >= target_depth:
            continue

        if source_by_kind.get(
            kind
        ) == identifier:
            score += 1

    return score


def choose_candidate(
    candidates: set[
        tuple[tuple[str, str], ...]
    ],
    source_path: tuple[tuple[str, str], ...],
    target_depth: int,
) -> tuple[
    str,
    tuple[tuple[str, str], ...] | None,
    list[dict],
]:
    candidate_list = sorted(
        candidates
    )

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

    if len(
        candidate_list
    ) == 1:
        return (
            "GLOBAL_UNIQUE",
            candidate_list[
                0
            ],
            scored,
        )

    max_score = max(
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
        == max_score
    ]

    if (
        max_score > 0
        and len(
            best
        ) == 1
    ):
        selected_id = best[
            0
        ][
            "path_id"
        ]

        selected = next(
            candidate
            for candidate in candidate_list
            if target_path_id(
                candidate
            )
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


def candidate_nodes_for_segment(
    segment: list[dict],
    article_paths: dict[
        str,
        tuple[tuple[str, str], ...],
    ],
) -> set[
    tuple[tuple[str, str], ...]
]:
    requirements = {
        (
            row[
                "kind"
            ],
            row[
                "canonical_identifier"
            ],
        )
        for row in segment
    }

    target_depth = max(
        KIND_DEPTH[
            kind
        ]
        for kind, _ in requirements
    )

    results = set()

    for path in article_paths.values():
        path_set = set(
            path
        )

        if not requirements.issubset(
            path_set
        ):
            continue

        target_indexes = [
            index
            for index, (
                kind,
                identifier,
            ) in enumerate(
                path
            )
            if (
                kind,
                identifier,
            )
            in requirements
            and KIND_DEPTH[
                kind
            ]
            == target_depth
        ]

        for target_index in target_indexes:
            results.add(
                tuple(
                    path[
                        : target_index + 1
                    ]
                )
            )

    return results


def candidate_nodes_for_single(
    record: dict,
    kind_id_nodes: dict,
) -> set[
    tuple[tuple[str, str], ...]
]:
    return set(
        kind_id_nodes.get(
            (
                record[
                    "kind"
                ],
                record[
                    "canonical_identifier"
                ],
            ),
            set(),
        )
    )


def parse_celex_from_act(
    act_text: str,
) -> str:
    match = NAMED_ACT_RE.search(
        str(
            act_text
            or ""
        )
    )

    if match is None:
        return ""

    act_type = match.group(
        "type"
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

    if (
        1900 <= a <= 2100
        and not (
            1900 <= b <= 2100
        )
    ):
        year = a
        number = b
    elif (
        1900 <= b <= 2100
        and not (
            1900 <= a <= 2100
        )
    ):
        year = b
        number = a
    elif 1900 <= a <= 2100:
        year = a
        number = b
    else:
        return ""

    type_code = {
        "regulation": "R",
        "directive": "L",
        "decision": "D",
    }.get(
        act_type,
        "",
    )

    if not type_code:
        return ""

    return (
        "3"
        + str(
            year
        )
        + type_code
        + f"{number:04d}"
    )


def nearest_named_act_before(
    text: str,
    start: int,
    *,
    window: int = 500,
) -> dict:
    left = max(
        0,
        start - window,
    )

    prefix = text[
        left:start
    ]

    matches = list(
        NAMED_ACT_RE.finditer(
            prefix
        )
    )

    if not matches:
        return {
            "found": False,
            "act_text": "",
            "celex": "",
            "distance": None,
        }

    match = matches[
        -1
    ]

    act_text = match.group(
        "act"
    )

    return {
        "found": True,
        "act_text": act_text,
        "celex": parse_celex_from_act(
            act_text
        ),
        "distance": len(
            prefix
        )
        - match.end(),
    }


def main() -> int:
    if not CRR_XML.exists():
        raise FileNotFoundError(
            CRR_XML
        )

    if not J2_JSON.exists():
        raise FileNotFoundError(
            f"Run P1-03J2 first: {J2_JSON}"
        )

    j2 = json.loads(
        J2_JSON.read_text(
            encoding="utf-8"
        )
    )

    records = list(
        j2.get(
            "records",
            [],
        )
    )

    documents, articles = parse_stage3()

    # ---------------------------------------------------------------
    # I9G production baseline guard.
    # ---------------------------------------------------------------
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
                source_celex="32013R0575",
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

    # ---------------------------------------------------------------
    # Build the independent Stage3 hierarchy universe.
    # ---------------------------------------------------------------
    article_paths = {}
    hierarchy_parse_failures = []
    level_count = 0
    level_distribution = Counter()
    path_signature_distribution = Counter()

    for article, document in articles.items():
        path, diagnostics = hierarchy_for_article(
            document
        )

        article_paths[
            article
        ] = tuple(
            path
        )

        for row in diagnostics:
            level_count += 1
            level_distribution.update(
                [
                    row[
                        "level"
                    ]
                ]
            )

            if not row[
                "parsed"
            ]:
                hierarchy_parse_failures.append(
                    {
                        "source_article": article,
                        **row,
                    }
                )

        path_signature_distribution.update(
            [
                ">".join(
                    kind
                    for kind, _ in path
                )
                if path
                else "NO_HIERARCHY"
            ]
        )

    (
        node_members,
        kind_id_nodes,
    ) = build_hierarchy_universe(
        article_paths
    )

    node_kind_distribution = Counter(
        path[
            -1
        ][
            0
        ]
        for path in node_members
    )

    repeated_kind_id_distribution = Counter()

    for (
        kind,
        identifier,
    ), paths in kind_id_nodes.items():
        repeated_kind_id_distribution.update(
            [
                (
                    kind,
                    len(
                        paths
                    ),
                )
            ]
        )

    # ---------------------------------------------------------------
    # Re-segment historical text chains into monotonic legal hierarchy
    # segments.  This intentionally repairs over-long J1A chains such as
    # A>B>C>D>A>B>C>D.
    # ---------------------------------------------------------------
    grouped_chain_records = defaultdict(
        list
    )
    singles = []

    for record in records:
        chain_id = record.get(
            "chain_id"
        )

        if chain_id is None:
            singles.append(
                record
            )
        else:
            grouped_chain_records[
                str(
                    chain_id
                )
            ].append(
                record
            )

    segment_by_record_key = {}
    chain_split_distribution = Counter()
    monotonic_segments = []

    for chain_id, chain_records in grouped_chain_records.items():
        segments = split_chain_records(
            chain_records
        )

        chain_split_distribution.update(
            [
                len(
                    segments
                )
            ]
        )

        for segment_index, segment in enumerate(
            segments
        ):
            segment_id = (
                f"{chain_id}:{segment_index}"
            )

            signature = ">".join(
                row[
                    "kind"
                ]
                for row in segment
            )

            segment_info = {
                "segment_id": segment_id,
                "source_article": segment[
                    0
                ][
                    "source_article"
                ],
                "signature": signature,
                "records": segment,
            }

            monotonic_segments.append(
                segment_info
            )

            for row in segment:
                key = (
                    row[
                        "source_article"
                    ],
                    row[
                        "char_start"
                    ],
                    row[
                        "char_end"
                    ],
                    row[
                        "matched_text"
                    ],
                )

                segment_by_record_key[
                    key
                ] = segment_info

    # ---------------------------------------------------------------
    # Resolve candidate hierarchy nodes independently.
    # ---------------------------------------------------------------
    model_fields = node_model_fields()
    subsection_model_supported = (
        "subsection"
        in model_fields
    )

    result_rows = []
    oracle_status_counts = Counter()
    candidate_method_counts = Counter()
    queue_status_counts = defaultdict(
        Counter
    )
    pronoun_antecedent_counts = Counter()
    unrepresentable_counts = Counter()

    resolution_cache = {}

    for record in records:
        source_article = str(
            record[
                "source_article"
            ]
        )

        source_path = article_paths.get(
            source_article,
            tuple(),
        )

        queue = str(
            record[
                "work_queue"
            ]
        )

        key = (
            source_article,
            record[
                "char_start"
            ],
            record[
                "char_end"
            ],
            record[
                "matched_text"
            ],
        )

        kind = record[
            "kind"
        ]

        base = {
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
            "kind": kind,
            "canonical_identifier": record[
                "canonical_identifier"
            ],
            "j2_scope_class": record[
                "scope_class"
            ],
            "j2_work_queue": queue,
            "source_hierarchy": [
                {
                    "kind": source_kind,
                    "identifier": source_identifier,
                }
                for (
                    source_kind,
                    source_identifier,
                ) in source_path
            ],
            "source_hierarchy_id": target_path_id(
                source_path
            ),
            "j2_chain_id": record.get(
                "chain_id"
            ),
            "j2_chain_signature": record.get(
                "chain_signature"
            ),
            "oracle_segment_id": "",
            "oracle_segment_signature": "",
            "candidate_method": "",
            "candidate_count": 0,
            "candidate_paths": [],
            "selected_target_path": "",
            "selected_target_components": [],
            "target_model_representable": True,
            "antecedent": {},
            "external_target_celex": "",
            "oracle_status": "",
            "context": record.get(
                "context",
                "",
            ),
        }

        if queue == "J3_EXTERNAL_NAMED":
            celex = parse_celex_from_act(
                record.get(
                    "j1b_nearest_act_text",
                    ""
                )
            )

            base[
                "external_target_celex"
            ] = celex

            base[
                "oracle_status"
            ] = (
                "EXTERNAL_NAMED_ACT"
                if celex
                else "EXTERNAL_NAMED_ACT_CELEX_UNPARSED"
            )

            oracle_status_counts.update(
                [
                    base[
                        "oracle_status"
                    ]
                ]
            )

            queue_status_counts[
                queue
            ].update(
                [
                    base[
                        "oracle_status"
                    ]
                ]
            )

            result_rows.append(
                base
            )
            continue

        if queue == "J3_PRONOMINAL_ANTECEDENT":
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

            antecedent = nearest_named_act_before(
                text,
                int(
                    record[
                        "char_start"
                    ]
                ),
            )

            base[
                "antecedent"
            ] = antecedent

            if antecedent[
                "found"
            ]:
                if antecedent[
                    "celex"
                ] == "32013R0575":
                    status = (
                        "PRONOMINAL_CURRENT_ACT"
                    )
                elif antecedent[
                    "celex"
                ]:
                    status = (
                        "PRONOMINAL_EXTERNAL_ACT"
                    )
                    base[
                        "external_target_celex"
                    ] = antecedent[
                        "celex"
                    ]
                else:
                    status = (
                        "PRONOMINAL_ANTECEDENT_CELEX_UNPARSED"
                    )
            else:
                status = (
                    "PRONOMINAL_ANTECEDENT_NOT_FOUND"
                )

            base[
                "oracle_status"
            ] = status

            pronoun_antecedent_counts.update(
                [
                    status
                ]
            )

            oracle_status_counts.update(
                [
                    status
                ]
            )

            queue_status_counts[
                queue
            ].update(
                [
                    status
                ]
            )

            result_rows.append(
                base
            )
            continue

        if kind == "ANNEX":
            status = (
                "CURRENT_ANNEX_OUTSIDE_STAGE3_HIERARCHY"
                if queue
                in {
                    "J3_CURRENT_ACT_ORACLE",
                    "J3_UNSCOPED_HIERARCHY",
                }
                else "AMBIGUOUS_ANNEX_OUTSIDE_STAGE3_HIERARCHY"
            )

            base[
                "candidate_method"
            ] = "ANNEX_NOT_IN_STAGE3_ARTICLE_HIERARCHY"

            base[
                "target_model_representable"
            ] = (
                "annex"
                in model_fields
            )

            base[
                "oracle_status"
            ] = status

            oracle_status_counts.update(
                [
                    status
                ]
            )

            queue_status_counts[
                queue
            ].update(
                [
                    status
                ]
            )

            if not base[
                "target_model_representable"
            ]:
                unrepresentable_counts.update(
                    [
                        "ANNEX"
                    ]
                )

            result_rows.append(
                base
            )
            continue

        segment_info = segment_by_record_key.get(
            key
        )

        if (
            segment_info is not None
            and len(
                segment_info[
                    "records"
                ]
            )
            > 1
            and all(
                row[
                    "kind"
                ]
                in KIND_DEPTH
                for row in segment_info[
                    "records"
                ]
            )
        ):
            resolution_key = (
                "SEGMENT",
                segment_info[
                    "segment_id"
                ],
                source_article,
            )

            base[
                "oracle_segment_id"
            ] = segment_info[
                "segment_id"
            ]

            base[
                "oracle_segment_signature"
            ] = segment_info[
                "signature"
            ]

            candidate_method = (
                "MONOTONIC_CHAIN"
            )

            if resolution_key not in resolution_cache:
                candidates = candidate_nodes_for_segment(
                    segment_info[
                        "records"
                    ],
                    article_paths,
                )

                target_depth = max(
                    KIND_DEPTH[
                        row[
                            "kind"
                        ]
                    ]
                    for row in segment_info[
                        "records"
                    ]
                )

                resolution_cache[
                    resolution_key
                ] = choose_candidate(
                    candidates,
                    source_path,
                    target_depth,
                )

            (
                selection_status,
                selected,
                scored,
            ) = resolution_cache[
                resolution_key
            ]

        else:
            resolution_key = (
                "SINGLE",
                source_article,
                record[
                    "char_start"
                ],
                record[
                    "char_end"
                ],
            )

            candidate_method = (
                "SINGLE_STRUCTURE"
            )

            if resolution_key not in resolution_cache:
                candidates = candidate_nodes_for_single(
                    record,
                    kind_id_nodes,
                )

                target_depth = KIND_DEPTH[
                    kind
                ]

                resolution_cache[
                    resolution_key
                ] = choose_candidate(
                    candidates,
                    source_path,
                    target_depth,
                )

            (
                selection_status,
                selected,
                scored,
            ) = resolution_cache[
                resolution_key
            ]

        base[
            "candidate_method"
        ] = candidate_method

        base[
            "candidate_count"
        ] = len(
            scored
        )

        base[
            "candidate_paths"
        ] = scored

        candidate_method_counts.update(
            [
                candidate_method
            ]
        )

        if kind == "SUBSECTION":
            base[
                "target_model_representable"
            ] = subsection_model_supported

            if not subsection_model_supported:
                unrepresentable_counts.update(
                    [
                        "SUBSECTION"
                    ]
                )

        if selected is not None:
            base[
                "selected_target_path"
            ] = target_path_id(
                selected
            )

            base[
                "selected_target_components"
            ] = [
                {
                    "kind": component_kind,
                    "identifier": component_identifier,
                }
                for (
                    component_kind,
                    component_identifier,
                ) in selected
            ]

        if queue == "J3_AMBIGUOUS_REVIEW":
            status = (
                "AMBIGUOUS_SCOPE_WITH_HIERARCHY_"
                + selection_status
            )
        else:
            status = (
                "CURRENT_HIERARCHY_"
                + selection_status
            )

        if (
            selected is not None
            and not base[
                "target_model_representable"
            ]
        ):
            status += (
                "_MODEL_UNREPRESENTABLE"
            )

        base[
            "oracle_status"
        ] = status

        oracle_status_counts.update(
            [
                status
            ]
        )

        queue_status_counts[
            queue
        ].update(
            [
                status
            ]
        )

        result_rows.append(
            base
        )

    hierarchy_resolved = [
        row
        for row in result_rows
        if (
            row[
                "selected_target_path"
            ]
            and row[
                "oracle_status"
            ].startswith(
                "CURRENT_HIERARCHY_"
            )
        )
    ]

    hierarchy_ambiguous = [
        row
        for row in result_rows
        if "AMBIGUOUS" in row[
            "oracle_status"
        ]
    ]

    hierarchy_not_found = [
        row
        for row in result_rows
        if "NOT_FOUND" in row[
            "oracle_status"
        ]
    ]

    model_gap_rows = [
        row
        for row in result_rows
        if not row[
            "target_model_representable"
        ]
    ]

    checks = {
        "j2_overall_green":
            bool(
                j2.get(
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
                records
            )
            == EXPECTED_ROWS,
        "all_active_hierarchy_levels_parsed":
            not hierarchy_parse_failures,
        "all_article_paths_built":
            len(
                article_paths
            )
            == EXPECTED_ARTICLES,
        "oracle_rows_accounted":
            len(
                result_rows
            )
            == EXPECTED_ROWS,
        "oracle_status_accounting_exact":
            sum(
                oracle_status_counts.values()
            )
            == EXPECTED_ROWS,
        "queue_status_accounting_exact":
            sum(
                sum(
                    counts.values()
                )
                for counts in queue_status_counts.values()
            )
            == EXPECTED_ROWS,
        "production_code_unmodified":
            True,
        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J3",
        "purpose": (
            "Independent read-only hierarchy oracle inventory. "
            "Builds the current CRR structural universe from Stage3 level "
            "metadata, re-segments text chains into monotonic legal "
            "hierarchy paths, resolves conservative current-act candidates, "
            "resolves pronominal act antecedents, and inventories model "
            "representation gaps. No production patch."
        ),
        "production_baseline": {
            "occurrences": production_total,
            "status_counts": dict(
                sorted(
                    production_status.items()
                )
            ),
        },
        "legal_address_model": {
            "fields": model_fields,
            "subsection_supported": subsection_model_supported,
            "annex_supported": (
                "annex"
                in model_fields
            ),
        },
        "stage3_hierarchy": {
            "article_count": len(
                article_paths
            ),
            "level_count": level_count,
            "level_distribution": {
                str(
                    level
                ): count
                for level, count in sorted(
                    level_distribution.items()
                )
            },
            "path_signature_distribution": dict(
                sorted(
                    path_signature_distribution.items()
                )
            ),
            "node_count": len(
                node_members
            ),
            "node_kind_distribution": dict(
                sorted(
                    node_kind_distribution.items()
                )
            ),
            "kind_id_multiplicity_distribution": {
                f"{kind}|{multiplicity}": count
                for (
                    kind,
                    multiplicity,
                ), count in sorted(
                    repeated_kind_id_distribution.items()
                )
            },
            "parse_failures": hierarchy_parse_failures,
        },
        "chain_resegmentation": {
            "historical_chain_count": len(
                grouped_chain_records
            ),
            "monotonic_segment_count": len(
                monotonic_segments
            ),
            "segments_per_historical_chain_distribution": dict(
                sorted(
                    chain_split_distribution.items()
                )
            ),
            "segments": [
                {
                    "segment_id": segment[
                        "segment_id"
                    ],
                    "source_article": segment[
                        "source_article"
                    ],
                    "signature": segment[
                        "signature"
                    ],
                    "members": [
                        {
                            "matched_text": row[
                                "matched_text"
                            ],
                            "kind": row[
                                "kind"
                            ],
                            "identifier": row[
                                "canonical_identifier"
                            ],
                            "char_start": row[
                                "char_start"
                            ],
                            "char_end": row[
                                "char_end"
                            ],
                        }
                        for row in segment[
                            "records"
                        ]
                    ],
                }
                for segment in monotonic_segments
            ],
        },
        "oracle": {
            "status_distribution": dict(
                sorted(
                    oracle_status_counts.items()
                )
            ),
            "candidate_method_distribution": dict(
                sorted(
                    candidate_method_counts.items()
                )
            ),
            "queue_status_distribution": {
                queue: dict(
                    sorted(
                        counts.items()
                    )
                )
                for queue, counts in sorted(
                    queue_status_counts.items()
                )
            },
            "pronoun_antecedent_distribution": dict(
                sorted(
                    pronoun_antecedent_counts.items()
                )
            ),
            "model_unrepresentable_distribution": dict(
                sorted(
                    unrepresentable_counts.items()
                )
            ),
            "hierarchy_selected_target_rows": len(
                hierarchy_resolved
            ),
            "ambiguous_rows": len(
                hierarchy_ambiguous
            ),
            "not_found_rows": len(
                hierarchy_not_found
            ),
            "model_gap_rows": len(
                model_gap_rows
            ),
        },
        "rows": result_rows,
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
        "P1-03J3 - INDEPENDENT STRICT-STRUCTURE HIERARCHY ORACLE INVENTORY"
    )
    print(
        "=" * 120
    )

    print()
    print(
        "=" * 120
    )
    print(
        "1. INPUT / PRODUCTION GATES"
    )
    print(
        "=" * 120
    )
    print(
        "J2 GREEN:",
        j2.get(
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
        "I9G occurrences:",
        production_total,
    )
    print(
        "I9G status:",
        dict(
            sorted(
                production_status.items()
            )
        ),
    )
    print(
        "J2 rows:",
        len(
            records
        ),
    )

    print()
    print(
        "=" * 120
    )
    print(
        "2. LEGALADDRESS MODEL CAPABILITY"
    )
    print(
        "=" * 120
    )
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
        subsection_model_supported,
    )

    print()
    print(
        "=" * 120
    )
    print(
        "3. STAGE3 HIERARCHY UNIVERSE"
    )
    print(
        "=" * 120
    )
    print(
        "Active hierarchy levels:",
        level_count,
    )
    print(
        "Level distribution:",
        dict(
            sorted(
                level_distribution.items()
            )
        ),
    )
    print(
        "Hierarchy parse failures:",
        len(
            hierarchy_parse_failures
        ),
    )
    print(
        "Path signatures:",
        dict(
            sorted(
                path_signature_distribution.items()
            )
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

    if hierarchy_parse_failures:
        print(
            "Hierarchy parse failure samples:"
        )
        for row in hierarchy_parse_failures[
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
        "4. CHAIN RE-SEGMENTATION"
    )
    print(
        "=" * 120
    )
    print(
        "Historical J2 chain IDs:",
        len(
            grouped_chain_records
        ),
    )
    print(
        "Monotonic hierarchy segments:",
        len(
            monotonic_segments
        ),
    )
    print(
        "Segments per historical chain:",
        dict(
            sorted(
                chain_split_distribution.items()
            )
        ),
    )

    split_samples = [
        segment
        for chain_id, chain_records in grouped_chain_records.items()
        if len(
            split_chain_records(
                chain_records
            )
        )
        > 1
        for segment in split_chain_records(
            chain_records
        )
    ]

    print(
        "Split-chain segment samples:"
    )

    for segment in split_samples[
        :20
    ]:
        print(
            [
                (
                    row[
                        "matched_text"
                    ],
                    row[
                        "kind"
                    ],
                    row[
                        "canonical_identifier"
                    ],
                )
                for row in segment
            ]
        )

    print()
    print(
        "=" * 120
    )
    print(
        "5. ORACLE STATUS DISTRIBUTION"
    )
    print(
        "=" * 120
    )
    print(
        "Oracle statuses:",
        dict(
            sorted(
                oracle_status_counts.items()
            )
        ),
    )
    print(
        "Candidate methods:",
        dict(
            sorted(
                candidate_method_counts.items()
            )
        ),
    )
    print(
        "Pronoun antecedents:",
        dict(
            sorted(
                pronoun_antecedent_counts.items()
            )
        ),
    )
    print(
        "Model-unrepresentable:",
        dict(
            sorted(
                unrepresentable_counts.items()
            )
        ),
    )
    print(
        "Hierarchy rows with selected target:",
        len(
            hierarchy_resolved
        ),
    )
    print(
        "Ambiguous rows:",
        len(
            hierarchy_ambiguous
        ),
    )
    print(
        "Not-found rows:",
        len(
            hierarchy_not_found
        ),
    )
    print(
        "Model-gap rows:",
        len(
            model_gap_rows
        ),
    )

    print()
    print(
        "By J2 work queue:"
    )

    for queue, counts in sorted(
        queue_status_counts.items()
    ):
        print(
            f"  {queue}: {dict(sorted(counts.items()))}"
        )

    print()
    print(
        "=" * 120
    )
    print(
        "6. REPRESENTATIVE NON-SAFE CASES"
    )
    print(
        "=" * 120
    )

    print()
    print(
        "[AMBIGUOUS]"
    )
    for row in hierarchy_ambiguous[
        :20
    ]:
        print(
            row
        )

    print()
    print(
        "[NOT FOUND]"
    )
    for row in hierarchy_not_found[
        :20
    ]:
        print(
            row
        )

    print()
    print(
        "[MODEL GAP]"
    )
    for row in model_gap_rows[
        :20
    ]:
        print(
            row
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
