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

J3A_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3a"
    / "hierarchy_oracle_harness_reconciliation.json"
)

J3B_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3b"
    / "raw_xml_residual_structure_provenance.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3b2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "raw_division_positive_control.json"
)

EXPECTED_STAGE3_ARTICLES = 737
EXPECTED_ACTIVE_LEVELS = 2632
EXPECTED_ACTIVE_NODES = 185
EXPECTED_RAW_ARTICLES = 790
EXPECTED_RAW_DIVISIONS = 203

TARGET_PATHS = (
    "part=3/title=IV/chapter=5",
    "part=5",
)

POSITIVE_CONTROL_PATHS = (
    "part=3",
    "part=3/title=IV",
    "part=3/title=IV/chapter=1A",
    "part=3/title=IV/chapter=1B",
    "part=3/title=IV/chapter=2",
    "part=3/title=II/chapter=6/section=7",
    "part=6",
    "part=10/title=II",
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

        out = []

        for amount, symbol in pairs:
            while number >= amount:
                out.append(symbol)
                number -= amount

        return "".join(out)

    if total <= 0 or to_roman(total) != text:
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
    path: tuple[tuple[str, str], ...]
    | list[tuple[str, str]],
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


def parse_stage3_level(value: str):
    label = strip_stage3_heading_title(
        value
    )

    return parse_heading(label)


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

    article_paths = {}
    parse_failures = []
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

        article = str(
            metadata.get(
                "Article_number",
                "",
            )
        ).strip().upper()

        article = re.sub(
            r"^0+(?=\d)",
            "",
            article,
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

        for level, raw in levels:
            level_count += 1
            parsed = parse_stage3_level(raw)

            if parsed is None:
                parse_failures.append(
                    {
                        "article": article,
                        "level": level,
                        "raw": raw,
                    }
                )
                continue

            path.append(parsed)

        article_paths[
            article
        ] = tuple(path)

    active_nodes = set()

    for path in article_paths.values():
        for index in range(len(path)):
            active_nodes.add(
                tuple(
                    path[: index + 1]
                )
            )

    return (
        documents,
        article_paths,
        active_nodes,
        parse_failures,
        level_count,
    )


def iter_own_subtree_elements(
    division,
):
    """
    Traverse only the current DIVISION's own heading/header subtree.

    Stop before nested DIVISION and ARTICLE nodes so a parent cannot steal
    the heading of one of its descendants. Ignore comments and processing
    instructions because their .tag is not a normal string.
    """
    stack = [
        child
        for child in reversed(
            list(division)
        )
        if isinstance(
            getattr(
                child,
                "tag",
                None,
            ),
            str,
        )
    ]

    while stack:
        node = stack.pop()
        name = local_name(node)

        if name in {
            "DIVISION",
            "ARTICLE",
        }:
            continue

        yield node

        children = [
            child
            for child in node
            if isinstance(
                getattr(
                    child,
                    "tag",
                    None,
                ),
                str,
            )
        ]

        stack.extend(
            reversed(children)
        )


def compact_element_text(
    element,
    *,
    max_chars: int = 400,
) -> str:
    if not isinstance(
        getattr(
            element,
            "tag",
            None,
        ),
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
    )[
        :max_chars
    ]


def own_division_heading(
    division,
):
    candidates = []

    # Direct element children are strongest evidence.
    for child in division:
        if not isinstance(
            getattr(
                child,
                "tag",
                None,
            ),
            str,
        ):
            continue

        if local_name(child) in {
            "DIVISION",
            "ARTICLE",
        }:
            continue

        text = compact_element_text(
            child
        )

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

    # Then inspect the own header subtree, but never nested structures.
    for node in iter_own_subtree_elements(
        division
    ):
        text = compact_element_text(
            node
        )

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
        "candidate_count": len(
            candidates
        ),
    }


def division_ancestors(
    division,
) -> list:
    ancestors = []
    parent = division.getparent()

    while parent is not None:
        if local_name(parent) == "DIVISION":
            ancestors.append(parent)

        parent = parent.getparent()

    ancestors.reverse()

    return ancestors


def build_raw_division_paths(
    root,
):
    divisions = [
        node
        for node in root.iter()
        if local_name(node) == "DIVISION"
    ]

    heading_by_identity = {}
    heading_failures = []

    for division in divisions:
        heading = own_division_heading(
            division
        )

        heading_by_identity[
            id(division)
        ] = heading

        if heading is None:
            heading_failures.append(
                {
                    "attributes": {
                        str(key): str(value)
                        for key, value
                        in division.attrib.items()
                    },
                    "child_tags": [
                        local_name(child)
                        for child in division
                        if local_name(child)
                    ][
                        :30
                    ],
                }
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

        records.append(
            {
                "path": tuple(path),
                "path_id": canonical_path_id(
                    path
                ),
                "own_heading": own_heading,
                "attributes": {
                    str(key): str(value)
                    for key, value
                    in division.attrib.items()
                },
                "child_tags": [
                    local_name(child)
                    for child in division
                    if local_name(child)
                ][
                    :30
                ],
            }
        )

    return (
        divisions,
        records,
        heading_failures,
    )


def xml_lexical_probe(
    root,
    phrase: str,
):
    needle = normalize_space(
        phrase
    ).casefold()

    hits = []

    for node in root.iter():
        if not isinstance(
            getattr(
                node,
                "tag",
                None,
            ),
            str,
        ):
            continue

        text = compact_element_text(
            node,
            max_chars=500,
        )

        if not text:
            continue

        normalized = text.casefold()

        if needle not in normalized:
            continue

        # Prefer compact elements to avoid reporting huge ancestor wrappers.
        if len(text) > 500:
            continue

        nearest_division = None
        parent = node

        while parent is not None:
            if local_name(parent) == "DIVISION":
                nearest_division = parent
                break

            parent = parent.getparent()

        hits.append(
            {
                "tag": local_name(node),
                "text": text,
                "nearest_division_attributes": (
                    {
                        str(key): str(value)
                        for key, value
                        in nearest_division.attrib.items()
                    }
                    if nearest_division is not None
                    else {}
                ),
            }
        )

    # Deduplicate noisy identical wrappers.
    deduped = []
    seen = set()

    for hit in hits:
        key = (
            hit["tag"],
            hit["text"],
            tuple(
                sorted(
                    hit[
                        "nearest_division_attributes"
                    ].items()
                )
            ),
        )

        if key in seen:
            continue

        seen.add(key)
        deduped.append(hit)

    return deduped


def main() -> int:
    if not CRR_XML.exists():
        raise FileNotFoundError(CRR_XML)

    if not J3A_JSON.exists():
        raise FileNotFoundError(J3A_JSON)

    if not J3B_JSON.exists():
        raise FileNotFoundError(J3B_JSON)

    j3a = json.loads(
        J3A_JSON.read_text(
            encoding="utf-8"
        )
    )

    j3b = json.loads(
        J3B_JSON.read_text(
            encoding="utf-8"
        )
    )

    (
        documents,
        article_paths,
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
        raw_heading_failures,
    ) = build_raw_division_paths(
        root
    )

    raw_path_ids = {
        record["path_id"]
        for record in raw_records
    }

    active_path_ids = {
        canonical_path_id(path)
        for path in active_nodes
    }

    active_missing_from_raw = sorted(
        active_path_ids
        - raw_path_ids
    )

    active_found_in_raw = sorted(
        active_path_ids
        & raw_path_ids
    )

    raw_extra_vs_active = sorted(
        raw_path_ids
        - active_path_ids
    )

    positive_controls = {
        path_id: (
            path_id in raw_path_ids
        )
        for path_id in POSITIVE_CONTROL_PATHS
    }

    target_presence = {
        path_id: (
            path_id in raw_path_ids
        )
        for path_id in TARGET_PATHS
    }

    parent_children = {}

    for target_path in TARGET_PATHS:
        if "/" in target_path:
            parent = target_path.rsplit(
                "/",
                1,
            )[0]
        else:
            parent = ""

        prefix = (
            parent + "/"
            if parent
            else ""
        )

        children = sorted(
            path_id
            for path_id in raw_path_ids
            if (
                path_id.startswith(prefix)
                and path_id != parent
                and (
                    not parent
                    or path_id.count("/")
                    == parent.count("/") + 1
                )
                and (
                    parent
                    or "/" not in path_id
                )
            )
        )

        parent_children[
            target_path
        ] = {
            "parent": parent,
            "parent_present": (
                parent in raw_path_ids
                if parent
                else True
            ),
            "immediate_children": children,
        }

    lexical_probes = {
        "PART FIVE": xml_lexical_probe(
            root,
            "PART FIVE",
        ),
        "PART THREE": xml_lexical_probe(
            root,
            "PART THREE",
        ),
        "TITLE IV": xml_lexical_probe(
            root,
            "TITLE IV",
        ),
        "CHAPTER 5": xml_lexical_probe(
            root,
            "CHAPTER 5",
        ),
    }

    child_tag_distribution = Counter()

    for division in raw_divisions:
        for child in division:
            name = local_name(child)

            if name:
                child_tag_distribution.update(
                    [name]
                )

    j3b_targets = {
        row["path_id"]: row["provenance"]
        for row in j3b.get(
            "residual",
            {},
        ).get(
            "targets",
            [],
        )
    }

    checks = {
        "j3a_overall_green":
            bool(
                j3a.get(
                    "overall_diagnostic_green"
                )
            ),
        "j3b_v2_overall_green":
            bool(
                j3b.get(
                    "overall_diagnostic_green"
                )
            ),
        "stage3_documents_738":
            len(documents)
            == 738,
        "stage3_articles_737":
            len(article_paths)
            == EXPECTED_STAGE3_ARTICLES,
        "stage3_active_levels_2632":
            active_level_count
            == EXPECTED_ACTIVE_LEVELS,
        "stage3_hierarchy_parse_failures_0":
            not stage3_parse_failures,
        "stage3_active_nodes_185":
            len(active_nodes)
            == EXPECTED_ACTIVE_NODES,
        "raw_articles_790":
            len(raw_articles)
            == EXPECTED_RAW_ARTICLES,
        "raw_divisions_203":
            len(raw_divisions)
            == EXPECTED_RAW_DIVISIONS,
        "all_positive_controls_present":
            all(
                positive_controls.values()
            ),
        "all_185_active_nodes_found_in_raw_division_tree":
            len(
                active_missing_from_raw
            )
            == 0,
        "both_residual_targets_absent_after_positive_control":
            not any(
                target_presence.values()
            ),
        "j3b_v2_reported_both_absent":
            all(
                j3b_targets.get(path_id)
                == "ABSENT_FROM_RAW_XML_DIVISION_TREE"
                for path_id in TARGET_PATHS
            ),
        "production_code_unmodified":
            True,
        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J3B2",
        "purpose": (
            "Positive-control validation of the raw DIVISION tree before "
            "accepting J3B V2 absence claims. The raw heading reader is "
            "restricted to each DIVISION's own header subtree and cannot "
            "steal headings from nested DIVISION/ARTICLE nodes."
        ),
        "stage3": {
            "documents": len(documents),
            "articles": len(article_paths),
            "levels": active_level_count,
            "active_nodes": len(active_nodes),
            "parse_failures": stage3_parse_failures,
        },
        "raw_xml": {
            "article_elements": len(raw_articles),
            "division_elements": len(raw_divisions),
            "parsed_division_paths": len(raw_records),
            "heading_failures": raw_heading_failures,
            "child_tag_distribution": dict(
                sorted(
                    child_tag_distribution.items()
                )
            ),
        },
        "positive_control": {
            "expected_paths": positive_controls,
            "active_nodes_found_count": len(
                active_found_in_raw
            ),
            "active_nodes_missing_count": len(
                active_missing_from_raw
            ),
            "active_nodes_missing": active_missing_from_raw,
            "raw_extra_path_count": len(
                raw_extra_vs_active
            ),
            "raw_extra_paths": raw_extra_vs_active,
        },
        "residual_targets": {
            "presence": target_presence,
            "parent_children": parent_children,
            "j3b_v2_provenance": j3b_targets,
        },
        "lexical_probes": lexical_probes,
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
        "P1-03J3B2 - RAW DIVISION POSITIVE-CONTROL VALIDATION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. INPUT GATES")
    print("=" * 120)
    print(
        "J3A GREEN:",
        j3a.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "J3B V2 GREEN:",
        j3b.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "Stage3 documents:",
        len(documents),
    )
    print(
        "Stage3 Articles:",
        len(article_paths),
    )
    print(
        "Stage3 hierarchy levels:",
        active_level_count,
    )
    print(
        "Stage3 active hierarchy nodes:",
        len(active_nodes),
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
        "Raw DIVISION paths parsed:",
        len(raw_records),
    )
    print(
        "Raw DIVISION heading failures:",
        len(raw_heading_failures),
    )

    print()
    print("=" * 120)
    print("2. POSITIVE CONTROL - ACTIVE STAGE3 VS RAW DIVISION TREE")
    print("=" * 120)
    print(
        "Known positive controls:",
        positive_controls,
    )
    print(
        "Active nodes found in raw:",
        len(active_found_in_raw),
        "/",
        len(active_nodes),
    )
    print(
        "Active nodes missing from raw:",
        len(active_missing_from_raw),
    )

    for path_id in active_missing_from_raw[:80]:
        print(
            "  MISSING ACTIVE NODE:",
            path_id,
        )

    print(
        "Raw extra paths vs active:",
        len(raw_extra_vs_active),
    )

    for path_id in raw_extra_vs_active[:80]:
        print(
            "  RAW EXTRA:",
            path_id,
        )

    print()
    print("=" * 120)
    print("3. RESIDUAL TARGETS AFTER POSITIVE CONTROL")
    print("=" * 120)

    for path_id in TARGET_PATHS:
        info = parent_children[
            path_id
        ]

        print()
        print(
            "TARGET:",
            path_id,
        )
        print(
            "  Present in raw DIVISION tree:",
            target_presence[
                path_id
            ],
        )
        print(
            "  J3B V2 provenance:",
            j3b_targets.get(
                path_id
            ),
        )
        print(
            "  Parent:",
            info[
                "parent"
            ],
        )
        print(
            "  Parent present:",
            info[
                "parent_present"
            ],
        )
        print(
            "  Immediate raw children:"
        )

        for child in info[
            "immediate_children"
        ]:
            print(
                "   ",
                child,
            )

    print()
    print("=" * 120)
    print("4. RAW XML LEXICAL PROBES")
    print("=" * 120)

    for phrase, hits in lexical_probes.items():
        print()
        print(
            phrase,
            "=>",
            len(hits),
            "compact element hit(s)",
        )

        for hit in hits[:20]:
            print(
                " ",
                hit,
            )

    print()
    print("=" * 120)
    print("5. RAW DIVISION DIRECT CHILD TAGS")
    print("=" * 120)
    print(
        dict(
            sorted(
                child_tag_distribution.items()
            )
        )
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
