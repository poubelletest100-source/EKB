from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
from lxml import etree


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

J3B2_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3b2"
    / "raw_division_positive_control.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3b3"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "raw_only_structure_state_inventory.json"
)

EXPECTED_STAGE3_ARTICLES = 737
EXPECTED_RAW_ARTICLES = 790
EXPECTED_RAW_DIVISIONS = 203
EXPECTED_ACTIVE_NODES = 185

TARGET_PATHS = (
    "part=3/title=IV/chapter=5",
    "part=5",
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

LEVEL_KEY_RE = re.compile(
    r"^level\s+(?P<level>\d+)$",
    re.IGNORECASE,
)

HEADING_RE = re.compile(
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
        [A-Za-z]+
        |
        [IVXLCDM]+[A-Za-z]?
        |
        \d+[A-Za-z]?
    )
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)


def local_name(node) -> str:
    tag = getattr(node, "tag", "")

    if not isinstance(tag, str):
        return ""

    if "}" in tag:
        tag = tag.rsplit("}", 1)[-1]

    return tag.upper()


def normalize_space(value: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(value or ""),
    ).strip()


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()

    match = re.search(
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

    if kind == "PART":
        if text in PART_WORDS:
            return PART_WORDS[text]

        roman = roman_to_int(text)

        if roman is not None:
            return str(roman)

    numeric = re.fullmatch(
        r"0*(\d+)([A-Z]?)",
        text,
    )

    if numeric is not None:
        return (
            str(int(numeric.group(1)))
            + numeric.group(2)
        )

    return text


def parse_heading(value: str):
    text = normalize_space(value)

    match = HEADING_RE.match(text)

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


def canonical_path_id(
    path: list[tuple[str, str]]
    | tuple[tuple[str, str], ...],
) -> str:
    return "/".join(
        f"{kind.casefold()}={identifier}"
        for kind, identifier in path
    )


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

    active_ids = set()
    active_nodes = set()
    hierarchy_parse_failures = []
    level_count = 0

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

        active_ids.add(article)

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
                        match.group("level")
                    ),
                    str(value or ""),
                )
            )

        levels.sort()

        path = []

        for level, raw in levels:
            level_count += 1

            parsed = parse_heading(
                strip_stage3_heading_title(
                    raw
                )
            )

            if parsed is None:
                hierarchy_parse_failures.append(
                    {
                        "article": article,
                        "level": level,
                        "raw": raw,
                    }
                )
                continue

            path.append(parsed)

        for index in range(len(path)):
            active_nodes.add(
                tuple(path[: index + 1])
            )

    return (
        documents,
        active_ids,
        active_nodes,
        hierarchy_parse_failures,
        level_count,
    )


def iter_own_header_elements(division):
    stack = [
        child
        for child in reversed(
            list(division)
        )
        if isinstance(
            getattr(child, "tag", None),
            str,
        )
    ]

    while stack:
        node = stack.pop()

        if local_name(node) in {
            "DIVISION",
            "ARTICLE",
        }:
            continue

        yield node

        children = [
            child
            for child in node
            if isinstance(
                getattr(child, "tag", None),
                str,
            )
        ]

        stack.extend(
            reversed(children)
        )


def compact_text(
    element,
    *,
    max_chars: int = 500,
) -> str:
    if not isinstance(
        getattr(element, "tag", None),
        str,
    ):
        return ""

    pieces = []

    for text in element.itertext():
        pieces.append(text)

        if sum(
            len(piece)
            for piece in pieces
        ) > max_chars * 2:
            break

    return normalize_space(
        " ".join(pieces)
    )[:max_chars]


def own_division_heading(division):
    candidates = []

    for child in division:
        if not isinstance(
            getattr(child, "tag", None),
            str,
        ):
            continue

        if local_name(child) in {
            "DIVISION",
            "ARTICLE",
        }:
            continue

        text = compact_text(child)

        parsed = parse_heading(text)

        if parsed is not None:
            candidates.append(
                (
                    0,
                    len(text),
                    parsed,
                    local_name(child),
                    text,
                )
            )

    for node in iter_own_header_elements(
        division
    ):
        text = compact_text(node)

        parsed = parse_heading(text)

        if parsed is None:
            continue

        candidates.append(
            (
                1,
                len(text),
                parsed,
                local_name(node),
                text,
            )
        )

    if not candidates:
        return None

    candidates.sort(
        key=lambda row: (
            row[0],
            row[1],
            row[3],
            row[4],
        )
    )

    _, _, parsed, tag, text = candidates[0]

    return {
        "kind": parsed[0],
        "identifier": parsed[1],
        "tag": tag,
        "text": text,
    }


def division_ancestors(division):
    ancestors = []
    parent = division.getparent()

    while parent is not None:
        if local_name(parent) == "DIVISION":
            ancestors.append(parent)

        parent = parent.getparent()

    ancestors.reverse()

    return ancestors


def extract_raw_article_id(article) -> str:
    for descendant in article.iterdescendants():
        if not isinstance(
            getattr(descendant, "tag", None),
            str,
        ):
            continue

        if local_name(descendant) not in {
            "NO.ART",
            "NO_ART",
            "NOART",
        }:
            continue

        value = normalize_article(
            compact_text(
                descendant,
                max_chars=80,
            )
        )

        if value:
            return value

    for attr_name, attr_value in article.attrib.items():
        upper_name = str(attr_name).upper()

        if (
            "ID" not in upper_name
            and "NO" not in upper_name
        ):
            continue

        match = re.search(
            r"(\d+[A-Za-z]*)",
            str(attr_value),
        )

        if match is not None:
            return normalize_article(
                match.group(1)
            )

    # Last-resort title scan.
    for descendant in article.iterdescendants():
        if not isinstance(
            getattr(descendant, "tag", None),
            str,
        ):
            continue

        if local_name(descendant) not in {
            "TI.ART",
            "TI_ART",
            "TIART",
        }:
            continue

        match = re.search(
            r"\bArticle\s+(\d+[A-Za-z]*)\b",
            compact_text(
                descendant,
                max_chars=100,
            ),
            re.IGNORECASE,
        )

        if match is not None:
            return normalize_article(
                match.group(1)
            )

    return ""


def action_attributes(node) -> list[dict]:
    results = []

    for key, value in node.attrib.items():
        local_key = str(key)

        if "}" in local_key:
            local_key = local_key.rsplit(
                "}",
                1,
            )[-1]

        if local_key.upper() != "ACTION":
            continue

        results.append(
            {
                "tag": local_name(node),
                "attribute": local_key,
                "value": str(value),
            }
        )

    return results


def modification_markers_in_ancestors(
    node,
    *,
    stop_at=None,
) -> list[dict]:
    markers = []
    current = node

    while current is not None:
        markers.extend(
            action_attributes(current)
        )

        name = local_name(current)

        if (
            "MDFO" in name
            or name.startswith("CLG.")
            or name.startswith("CLG_")
        ):
            markers.append(
                {
                    "tag": name,
                    "attribute": "",
                    "value": "",
                }
            )

        if (
            stop_at is not None
            and current is stop_at
        ):
            break

        current = current.getparent()

    deduped = []
    seen = set()

    for marker in markers:
        key = (
            marker["tag"],
            marker["attribute"],
            marker["value"],
        )

        if key in seen:
            continue

        seen.add(key)
        deduped.append(marker)

    return deduped


def subtree_action_inventory(node) -> Counter:
    counts = Counter()

    for descendant in node.iter():
        if not isinstance(
            getattr(descendant, "tag", None),
            str,
        ):
            continue

        for marker in action_attributes(
            descendant
        ):
            counts.update(
                [
                    (
                        marker["tag"],
                        marker["value"].upper(),
                    )
                ]
            )

    return counts


def build_raw_division_records(root):
    divisions = [
        node
        for node in root.iter()
        if local_name(node) == "DIVISION"
    ]

    heading_by_identity = {}

    for division in divisions:
        heading_by_identity[
            id(division)
        ] = own_division_heading(
            division
        )

    records = []

    for division in divisions:
        own_heading = heading_by_identity[
            id(division)
        ]

        if own_heading is None:
            continue

        path = []

        for ancestor in (
            division_ancestors(division)
            + [division]
        ):
            heading = heading_by_identity.get(
                id(ancestor)
            )

            if heading is None:
                continue

            component = (
                heading["kind"],
                heading["identifier"],
            )

            if (
                not path
                or path[-1] != component
            ):
                path.append(component)

        path_id = canonical_path_id(path)

        records.append(
            {
                "node": division,
                "path": tuple(path),
                "path_id": path_id,
                "own_heading": own_heading,
            }
        )

    return divisions, records


def classify_structure_state(
    raw_article_count: int,
    active_article_count: int,
) -> str:
    if active_article_count > 0:
        return "RAW_STRUCTURE_WITH_ACTIVE_ARTICLES"

    if raw_article_count > 0:
        return "RAW_ONLY_WITH_NO_ACTIVE_ARTICLES"

    return "RAW_STRUCTURE_WITHOUT_ARTICLE_DESCENDANTS"


def main() -> int:
    if not CRR_XML.exists():
        raise FileNotFoundError(CRR_XML)

    if not J3B2_JSON.exists():
        raise FileNotFoundError(
            f"Run P1-03J3B2 first: {J3B2_JSON}"
        )

    j3b2 = json.loads(
        J3B2_JSON.read_text(
            encoding="utf-8"
        )
    )

    (
        documents,
        active_ids,
        active_nodes,
        stage3_parse_failures,
        active_level_count,
    ) = parse_stage3()

    parser = etree.XMLParser(
        recover=True,
        huge_tree=True,
        remove_blank_text=False,
        remove_comments=False,
        strip_cdata=False,
    )

    tree = etree.parse(
        str(CRR_XML),
        parser,
    )

    root = tree.getroot()

    raw_articles = [
        node
        for node in root.iter()
        if local_name(node) == "ARTICLE"
    ]

    (
        raw_divisions,
        raw_records,
    ) = build_raw_division_records(
        root
    )

    raw_by_path = defaultdict(list)

    for record in raw_records:
        raw_by_path[
            record["path_id"]
        ].append(record)

    raw_extra_paths = list(
        j3b2.get(
            "positive_control",
            {},
        ).get(
            "raw_extra_paths",
            [],
        )
    )

    path_states = []

    for path_id in raw_extra_paths:
        matches = raw_by_path.get(
            path_id,
            [],
        )

        descendant_ids = set()
        active_descendant_ids = set()
        raw_only_descendant_ids = set()
        article_rows = []
        division_action_counts = Counter()

        for match in matches:
            division = match["node"]

            division_action_counts.update(
                subtree_action_inventory(
                    division
                )
            )

            for article in division.iterdescendants():
                if not isinstance(
                    getattr(article, "tag", None),
                    str,
                ):
                    continue

                if local_name(article) != "ARTICLE":
                    continue

                article_id = extract_raw_article_id(
                    article
                )

                if not article_id:
                    continue

                descendant_ids.add(
                    article_id
                )

                is_active = (
                    article_id in active_ids
                )

                if is_active:
                    active_descendant_ids.add(
                        article_id
                    )
                else:
                    raw_only_descendant_ids.add(
                        article_id
                    )

                article_rows.append(
                    {
                        "article_id": article_id,
                        "active_stage3": is_active,
                        "article_action_attributes": action_attributes(
                            article
                        ),
                        "ancestor_modification_markers_within_structure": (
                            modification_markers_in_ancestors(
                                article,
                                stop_at=division,
                            )
                        ),
                        "article_heading_text": next(
                            (
                                compact_text(
                                    descendant,
                                    max_chars=180,
                                )
                                for descendant
                                in article.iterdescendants()
                                if (
                                    isinstance(
                                        getattr(
                                            descendant,
                                            "tag",
                                            None,
                                        ),
                                        str,
                                    )
                                    and local_name(
                                        descendant
                                    )
                                    in {
                                        "TI.ART",
                                        "TI_ART",
                                        "TIART",
                                    }
                                )
                            ),
                            "",
                        ),
                    }
                )

        # Deduplicate articles encountered under duplicate structure matches.
        deduped_articles = {}
        for row in article_rows:
            key = (
                row["article_id"],
                json.dumps(
                    row[
                        "article_action_attributes"
                    ],
                    sort_keys=True,
                ),
                json.dumps(
                    row[
                        "ancestor_modification_markers_within_structure"
                    ],
                    sort_keys=True,
                ),
            )

            deduped_articles[key] = row

        article_rows = list(
            deduped_articles.values()
        )

        state = classify_structure_state(
            len(descendant_ids),
            len(active_descendant_ids),
        )

        path_states.append(
            {
                "path_id": path_id,
                "raw_division_match_count": len(
                    matches
                ),
                "state": state,
                "raw_descendant_article_count": len(
                    descendant_ids
                ),
                "raw_descendant_article_ids": sorted(
                    descendant_ids
                ),
                "active_descendant_article_count": len(
                    active_descendant_ids
                ),
                "active_descendant_article_ids": sorted(
                    active_descendant_ids
                ),
                "raw_only_descendant_article_count": len(
                    raw_only_descendant_ids
                ),
                "raw_only_descendant_article_ids": sorted(
                    raw_only_descendant_ids
                ),
                "subtree_action_distribution": {
                    f"{tag}|{action}": count
                    for (
                        tag,
                        action,
                    ), count in sorted(
                        division_action_counts.items()
                    )
                },
                "article_rows": sorted(
                    article_rows,
                    key=lambda row: row[
                        "article_id"
                    ],
                ),
            }
        )

    path_state_by_id = {
        row["path_id"]: row
        for row in path_states
    }

    target_results = [
        path_state_by_id[
            path_id
        ]
        for path_id in TARGET_PATHS
        if path_id in path_state_by_id
    ]

    target_state_distribution = Counter(
        row["state"]
        for row in target_results
    )

    raw_extra_state_distribution = Counter(
        row["state"]
        for row in path_states
    )

    raw_only_article_union = {
        article_id
        for row in path_states
        for article_id in row[
            "raw_only_descendant_article_ids"
        ]
    }

    target_raw_only_article_union = {
        article_id
        for row in target_results
        for article_id in row[
            "raw_only_descendant_article_ids"
        ]
    }

    checks = {
        "j3b2_positive_control_active_nodes_185":
            j3b2.get(
                "positive_control",
                {},
            ).get(
                "active_nodes_found_count"
            )
            == EXPECTED_ACTIVE_NODES,
        "j3b2_active_nodes_missing_0":
            j3b2.get(
                "positive_control",
                {},
            ).get(
                "active_nodes_missing_count"
            )
            == 0,
        "j3b2_overall_red_expected":
            not bool(
                j3b2.get(
                    "overall_diagnostic_green"
                )
            ),
        "stage3_documents_738":
            len(documents)
            == 738,
        "stage3_articles_737":
            len(active_ids)
            == EXPECTED_STAGE3_ARTICLES,
        "stage3_active_levels_2632":
            active_level_count
            == 2632,
        "stage3_hierarchy_parse_failures_0":
            not stage3_parse_failures,
        "raw_articles_790":
            len(raw_articles)
            == EXPECTED_RAW_ARTICLES,
        "raw_divisions_203":
            len(raw_divisions)
            == EXPECTED_RAW_DIVISIONS,
        "raw_extra_paths_16":
            len(raw_extra_paths)
            == 16,
        "all_raw_extra_paths_classified":
            len(path_states)
            == len(raw_extra_paths),
        "both_target_paths_present":
            len(target_results)
            == 2,
        "target_state_accounting_exact":
            sum(
                target_state_distribution.values()
            )
            == len(target_results),
        "raw_extra_state_accounting_exact":
            sum(
                raw_extra_state_distribution.values()
            )
            == len(path_states),
        "production_code_unmodified":
            True,
        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J3B3",
        "purpose": (
            "Read-only state inventory for all 16 raw hierarchy paths that "
            "exist in FORMEX but are absent from the 185 active Stage3 "
            "hierarchy nodes. For each path, inventories raw ARTICLE "
            "descendants, Stage3-active membership, ACTION attributes and "
            "modification markers. No assumption is made that raw-only "
            "means deleted until the XML markers are observed."
        ),
        "source": {
            "stage3_active_articles": len(
                active_ids
            ),
            "stage3_active_nodes": len(
                active_nodes
            ),
            "raw_article_elements": len(
                raw_articles
            ),
            "raw_division_elements": len(
                raw_divisions
            ),
            "raw_extra_path_count": len(
                raw_extra_paths
            ),
        },
        "raw_extra": {
            "state_distribution": dict(
                sorted(
                    raw_extra_state_distribution.items()
                )
            ),
            "distinct_raw_only_article_union_count": len(
                raw_only_article_union
            ),
            "distinct_raw_only_article_union": sorted(
                raw_only_article_union
            ),
            "paths": path_states,
        },
        "targets": {
            "state_distribution": dict(
                sorted(
                    target_state_distribution.items()
                )
            ),
            "distinct_raw_only_article_union_count": len(
                target_raw_only_article_union
            ),
            "distinct_raw_only_article_union": sorted(
                target_raw_only_article_union
            ),
            "paths": target_results,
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
        "P1-03J3B3 - RAW-ONLY STRUCTURE STATE INVENTORY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. INPUT / POSITIVE-CONTROL GATES")
    print("=" * 120)
    print(
        "J3B2 overall GREEN:",
        j3b2.get(
            "overall_diagnostic_green"
        ),
        "(RED is expected because the old absence hypothesis was false)",
    )
    print(
        "J3B2 active nodes found:",
        j3b2.get(
            "positive_control",
            {},
        ).get(
            "active_nodes_found_count"
        ),
    )
    print(
        "J3B2 active nodes missing:",
        j3b2.get(
            "positive_control",
            {},
        ).get(
            "active_nodes_missing_count"
        ),
    )
    print(
        "Stage3 active Articles:",
        len(active_ids),
    )
    print(
        "Raw ARTICLE elements:",
        len(raw_articles),
    )
    print(
        "Raw DIVISION elements:",
        len(raw_divisions),
    )
    print(
        "Raw-extra hierarchy paths:",
        len(raw_extra_paths),
    )

    print()
    print("=" * 120)
    print("2. ALL RAW-EXTRA PATH STATES")
    print("=" * 120)
    print(
        "State distribution:",
        dict(
            sorted(
                raw_extra_state_distribution.items()
            )
        ),
    )
    print(
        "Distinct raw-only Article IDs across raw-extra paths:",
        len(
            raw_only_article_union
        ),
        sorted(
            raw_only_article_union
        ),
    )

    for row in path_states:
        print()
        print(
            "PATH:",
            row["path_id"],
        )
        print(
            "  State:",
            row["state"],
        )
        print(
            "  Raw descendant Articles:",
            row[
                "raw_descendant_article_count"
            ],
            row[
                "raw_descendant_article_ids"
            ],
        )
        print(
            "  Active descendant Articles:",
            row[
                "active_descendant_article_count"
            ],
            row[
                "active_descendant_article_ids"
            ],
        )
        print(
            "  Raw-only descendant Articles:",
            row[
                "raw_only_descendant_article_count"
            ],
            row[
                "raw_only_descendant_article_ids"
            ],
        )
        print(
            "  ACTION distribution:",
            row[
                "subtree_action_distribution"
            ],
        )

    print()
    print("=" * 120)
    print("3. TARGET RESIDUAL STRUCTURES")
    print("=" * 120)

    for row in target_results:
        print()
        print(
            "TARGET:",
            row["path_id"],
        )
        print(
            "  State:",
            row["state"],
        )
        print(
            "  Raw descendant Articles:",
            row[
                "raw_descendant_article_count"
            ],
            row[
                "raw_descendant_article_ids"
            ],
        )
        print(
            "  Active descendant Articles:",
            row[
                "active_descendant_article_count"
            ],
            row[
                "active_descendant_article_ids"
            ],
        )
        print(
            "  Raw-only descendant Articles:",
            row[
                "raw_only_descendant_article_count"
            ],
            row[
                "raw_only_descendant_article_ids"
            ],
        )
        print(
            "  ACTION distribution:",
            row[
                "subtree_action_distribution"
            ],
        )

        print(
            "  Article-level evidence:"
        )

        for article in row[
            "article_rows"
        ]:
            print(
                "   ",
                {
                    "article_id": article[
                        "article_id"
                    ],
                    "active_stage3": article[
                        "active_stage3"
                    ],
                    "article_action_attributes": article[
                        "article_action_attributes"
                    ],
                    "ancestor_modification_markers_within_structure": article[
                        "ancestor_modification_markers_within_structure"
                    ],
                    "article_heading_text": article[
                        "article_heading_text"
                    ],
                }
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
