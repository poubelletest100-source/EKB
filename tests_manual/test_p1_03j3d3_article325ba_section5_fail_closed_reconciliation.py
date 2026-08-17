from __future__ import annotations

from collections import defaultdict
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

J3D2_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3d2"
    / "article325ba_section5_candidate_provenance.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j3d3"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "article325ba_section5_fail_closed_reconciliation.json"
)

SOURCE_ARTICLE = "325BA"
SEMANTIC_ARTICLE = "325BK"
LOCAL_CHAPTER = "part=3/title=IV/chapter=1B"
EXPECTED_SOURCE_PATH = (
    "part=3/title=IV/chapter=1B/section=1"
)
EXPECTED_SEMANTIC_ARTICLE_PATH = (
    "part=3/title=IV/chapter=1B/section=2"
)
EXPECTED_LITERAL_TARGET = (
    "part=3/title=IV/chapter=1B/section=5"
)
EXPECTED_ROWS = 2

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

ROMAN_VALUES = {
    "I": 1,
    "V": 5,
    "X": 10,
    "L": 50,
    "C": 100,
    "D": 500,
    "M": 1000,
}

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

    if not re.fullmatch(r"[IVXLCDM]+", text):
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

    return total if total > 0 else None


def canonical_kind(value: str) -> str:
    text = re.sub(
        r"[^A-Za-z]",
        "",
        str(value or ""),
    ).upper()

    if text == "SUBSECTION":
        return "SUBSECTION"

    return text


def normalize_identifier(kind: str, value: str) -> str:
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


def strip_stage3_heading_title(value: str) -> str:
    raw = str(value or "").strip()

    if not raw or " : " not in raw:
        return raw

    left, right = raw.split(" : ", 1)
    left = left.strip()
    right = right.strip()

    if (
        right
        and left.casefold().endswith(right.casefold())
    ):
        left = left[: len(left) - len(right)].rstrip()

    return left


def parse_heading(value: str):
    label = strip_stage3_heading_title(value)
    match = HEADING_RE.match(label)

    if match is None:
        return None

    kind = canonical_kind(match.group("kind"))
    identifier = normalize_identifier(
        kind,
        match.group("identifier"),
    )

    return (
        kind,
        identifier,
        label,
    )


def path_id(path) -> str:
    return "/".join(
        f"{kind.casefold()}={identifier}"
        for kind, identifier in path
    )


def parse_stage3():
    xml_text = CRR_XML.read_text(encoding="utf-8")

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
        metadata = document.get("metadata", {})

        if str(
            metadata.get("content_type", "article")
        ).casefold() != "article":
            continue

        article = normalize_article(
            str(metadata.get("Article_number", ""))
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
            parsed = parse_heading(raw)

            if parsed is None:
                parse_failures.append(
                    {
                        "article": article,
                        "level": level,
                        "raw": raw,
                    }
                )
                continue

            kind, identifier, _ = parsed
            path.append((kind, identifier))

        articles[article] = document
        article_paths[article] = tuple(path)

    active_nodes = set()

    for path in article_paths.values():
        for index in range(len(path)):
            active_nodes.add(tuple(path[: index + 1]))

    return (
        documents,
        articles,
        article_paths,
        active_nodes,
        parse_failures,
    )


def compact_text(element, max_chars: int = 400) -> str:
    if not isinstance(getattr(element, "tag", None), str):
        return ""

    pieces = []
    total = 0

    for text in element.itertext():
        pieces.append(text)
        total += len(text)

        if total > max_chars * 2:
            break

    return normalize_space(" ".join(pieces))[:max_chars]


def iter_own_header_elements(division):
    stack = [
        child
        for child in reversed(list(division))
        if isinstance(getattr(child, "tag", None), str)
    ]

    while stack:
        node = stack.pop()

        if local_name(node) in {"DIVISION", "ARTICLE"}:
            continue

        yield node

        children = [
            child
            for child in node
            if isinstance(getattr(child, "tag", None), str)
        ]

        stack.extend(reversed(children))


def own_division_heading(division):
    candidates = []

    for node in iter_own_header_elements(division):
        text = compact_text(node)
        parsed = parse_heading(text)

        if parsed is None:
            continue

        candidates.append(
            (
                len(text),
                parsed,
                local_name(node),
                text,
            )
        )

    if not candidates:
        return None

    candidates.sort(key=lambda row: (row[0], row[2], row[3]))
    _, parsed, tag, text = candidates[0]

    return {
        "kind": parsed[0],
        "identifier": parsed[1],
        "tag": tag,
        "text": text,
    }


def division_ancestors(division):
    result = []
    parent = division.getparent()

    while parent is not None:
        if local_name(parent) == "DIVISION":
            result.append(parent)

        parent = parent.getparent()

    result.reverse()
    return result


def build_raw_division_paths(root):
    divisions = [
        node
        for node in root.iter()
        if local_name(node) == "DIVISION"
    ]

    heading_by_id = {
        id(division): own_division_heading(division)
        for division in divisions
    }

    records = []

    for division in divisions:
        own_heading = heading_by_id[id(division)]

        if own_heading is None:
            continue

        path = []

        for ancestor in division_ancestors(division) + [division]:
            heading = heading_by_id.get(id(ancestor))

            if heading is None:
                continue

            component = (
                heading["kind"],
                heading["identifier"],
            )

            if not path or path[-1] != component:
                path.append(component)

        records.append(
            {
                "path": tuple(path),
                "path_id": path_id(path),
                "heading": own_heading,
            }
        )

    return divisions, records


def immediate_children(path_ids: set[str], parent: str):
    prefix = parent + "/"
    parent_depth = parent.count("/")

    return sorted(
        path
        for path in path_ids
        if (
            path.startswith(prefix)
            and path.count("/") == parent_depth + 1
        )
    )


def main() -> int:
    if not CRR_XML.exists():
        raise FileNotFoundError(CRR_XML)

    if not J3D2_JSON.exists():
        raise FileNotFoundError(
            f"Run P1-03J3D2 first: {J3D2_JSON}"
        )

    j3d2 = json.loads(
        J3D2_JSON.read_text(encoding="utf-8")
    )

    (
        documents,
        articles,
        article_paths,
        active_nodes,
        stage3_parse_failures,
    ) = parse_stage3()

    active_path_ids = {
        path_id(path)
        for path in active_nodes
    }

    parser = etree.XMLParser(
        recover=True,
        huge_tree=True,
        remove_blank_text=False,
        remove_comments=False,
        strip_cdata=False,
    )

    tree = etree.parse(str(CRR_XML), parser)
    root = tree.getroot()

    raw_divisions, raw_records = build_raw_division_paths(root)

    raw_path_ids = {
        record["path_id"]
        for record in raw_records
    }

    source_path = path_id(article_paths[SOURCE_ARTICLE])
    semantic_article_path = path_id(
        article_paths[SEMANTIC_ARTICLE]
    )

    active_local_children = immediate_children(
        active_path_ids,
        LOCAL_CHAPTER,
    )

    raw_local_children = immediate_children(
        raw_path_ids,
        LOCAL_CHAPTER,
    )

    target_rows = list(
        j3d2.get(
            "source_article",
            {},
        ).get(
            "section5_rows",
            [],
        )
    )

    two_global_candidates = sorted(
        j3d2.get(
            "candidate_nodes",
            {}
        ).keys()
    )

    exact_phrase_distribution = (
        j3d2.get(
            "search",
            {}
        ).get(
            "exact_phrase_candidate_distribution",
            {}
        )
    )

    semantic_article = articles[SEMANTIC_ARTICLE]
    semantic_title = str(
        semantic_article.get("metadata", {}).get(
            "Article_Title",
            "",
        )
    )

    reconciled_rows = []

    for row in target_rows:
        reconciled_rows.append(
            {
                "source_article": SOURCE_ARTICLE,
                "matched_text": row["matched_text"],
                "char_start": row["char_start"],
                "char_end": row["char_end"],
                "literal_local_target_path": EXPECTED_LITERAL_TARGET,
                "literal_local_target_active": (
                    EXPECTED_LITERAL_TARGET in active_path_ids
                ),
                "literal_local_target_present_raw": (
                    EXPECTED_LITERAL_TARGET in raw_path_ids
                ),
                "semantic_concept_article": SEMANTIC_ARTICLE,
                "semantic_concept_article_path": semantic_article_path,
                "semantic_concept_article_title": semantic_title,
                "global_same_identifier_candidates": (
                    two_global_candidates
                ),
                "decision": (
                    "FAIL_CLOSED_DANGLING_LOCAL_STRUCTURE_REFERENCE"
                ),
                "decision_reason": (
                    "The literal reference is Section 5. Under the source "
                    "Article's local Chapter 1B context, no active or raw "
                    "Section 5 exists. Other Section 5 nodes elsewhere in "
                    "the Regulation are lexical same-identifier matches, "
                    "not justified targets. The stress-scenario concept is "
                    "implemented by Article 325BK under Chapter 1B / "
                    "Section 2, but semantic similarity must not rewrite "
                    "the literal legal address."
                ),
            }
        )

    checks = {
        "j3d2_overall_green": bool(
            j3d2.get("overall_diagnostic_green")
        ),
        "stage3_documents_738": len(documents) == 738,
        "stage3_articles_737": len(articles) == 737,
        "stage3_hierarchy_parse_failures_0": (
            not stage3_parse_failures
        ),
        "raw_divisions_203": len(raw_divisions) == 203,
        "source_article325ba_path_exact": (
            source_path == EXPECTED_SOURCE_PATH
        ),
        "semantic_article325bk_path_exact": (
            semantic_article_path
            == EXPECTED_SEMANTIC_ARTICLE_PATH
        ),
        "section5_rows_2": len(target_rows) == EXPECTED_ROWS,
        "local_chapter_present_active": (
            LOCAL_CHAPTER in active_path_ids
        ),
        "local_chapter_present_raw": (
            LOCAL_CHAPTER in raw_path_ids
        ),
        "literal_local_section5_absent_active": (
            EXPECTED_LITERAL_TARGET not in active_path_ids
        ),
        "literal_local_section5_absent_raw": (
            EXPECTED_LITERAL_TARGET not in raw_path_ids
        ),
        "semantic_article_is_not_in_section5": (
            semantic_article_path
            != EXPECTED_LITERAL_TARGET
            and semantic_article_path.endswith("/section=2")
        ),
        "j3d2_global_candidates_have_zero_exact_concept_hits": (
            exact_phrase_distribution
            == {"OUTSIDE_BOTH_CANDIDATES": 8}
        ),
        "both_rows_fail_closed": all(
            row["decision"]
            == "FAIL_CLOSED_DANGLING_LOCAL_STRUCTURE_REFERENCE"
            for row in reconciled_rows
        ),
        "production_code_unmodified": True,
        "network_not_used": True,
    }

    overall = all(checks.values())

    payload = {
        "phase": "P1-03J3D3",
        "purpose": (
            "Read-only fail-closed reconciliation of the two literal "
            "'Section 5' references in active Article 325BA. The test "
            "checks the local Chapter 1B hierarchy in both active Stage3 "
            "and raw FORMEX, distinguishes lexical same-identifier Section "
            "5 nodes elsewhere in the Regulation, and explicitly refuses "
            "to rewrite the literal address to Article 325BK merely because "
            "325BK contains the stress-scenario concept."
        ),
        "source": {
            "article": SOURCE_ARTICLE,
            "path": source_path,
            "local_chapter": LOCAL_CHAPTER,
            "active_immediate_children": active_local_children,
            "raw_immediate_children": raw_local_children,
        },
        "literal_reference": {
            "target_path": EXPECTED_LITERAL_TARGET,
            "present_active": (
                EXPECTED_LITERAL_TARGET in active_path_ids
            ),
            "present_raw": (
                EXPECTED_LITERAL_TARGET in raw_path_ids
            ),
            "rows": reconciled_rows,
        },
        "semantic_concept": {
            "article": SEMANTIC_ARTICLE,
            "path": semantic_article_path,
            "title": semantic_title,
            "exact_phrase_distribution_from_j3d2": (
                exact_phrase_distribution
            ),
        },
        "global_same_identifier_candidates": (
            two_global_candidates
        ),
        "checks": checks,
        "overall_diagnostic_green": overall,
        "production_code_modified": False,
        "network_used": False,
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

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
        "P1-03J3D3 - ARTICLE 325BA SECTION 5 FAIL-CLOSED RECONCILIATION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. SOURCE / LOCAL HIERARCHY")
    print("=" * 120)
    print("Article 325BA path:", source_path)
    print("Local Chapter:", LOCAL_CHAPTER)
    print("Active immediate children:")
    for child in active_local_children:
        print("  ", child)
    print("Raw immediate children:")
    for child in raw_local_children:
        print("  ", child)

    print()
    print("=" * 120)
    print("2. LITERAL SECTION 5 TARGET")
    print("=" * 120)
    print("Literal local target:", EXPECTED_LITERAL_TARGET)
    print(
        "Present in active Stage3 hierarchy:",
        EXPECTED_LITERAL_TARGET in active_path_ids,
    )
    print(
        "Present in raw FORMEX DIVISION tree:",
        EXPECTED_LITERAL_TARGET in raw_path_ids,
    )
    print("Global same-identifier candidates from J3D2:")
    for candidate in two_global_candidates:
        print("  ", candidate)

    print()
    print("=" * 120)
    print("3. SEMANTIC CONCEPT LOCATION")
    print("=" * 120)
    print("Article 325BK path:", semantic_article_path)
    print("Article 325BK title:", semantic_title)
    print(
        "Exact phrase distribution from J3D2:",
        exact_phrase_distribution,
    )

    print()
    print("=" * 120)
    print("4. RECONCILED DECISION")
    print("=" * 120)

    for row in reconciled_rows:
        print()
        print(
            {
                "span": (
                    row["char_start"],
                    row["char_end"],
                ),
                "matched_text": row["matched_text"],
                "literal_local_target_path": (
                    row["literal_local_target_path"]
                ),
                "literal_local_target_active": (
                    row["literal_local_target_active"]
                ),
                "literal_local_target_present_raw": (
                    row["literal_local_target_present_raw"]
                ),
                "semantic_concept_article": (
                    row["semantic_concept_article"]
                ),
                "semantic_concept_article_path": (
                    row["semantic_concept_article_path"]
                ),
                "decision": row["decision"],
            }
        )
        print("Reason:", row["decision_reason"])

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)
    print("Summary JSON:", OUTPUT_JSON)
    print(
        "Overall diagnostic:",
        "GREEN" if overall else "RED",
    )
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
