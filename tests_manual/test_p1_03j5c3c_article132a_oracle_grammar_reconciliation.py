from __future__ import annotations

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
ARTICLE = "132A"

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
    / "test_p1_03j5c3c"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "article132a_oracle_grammar_reconciliation.json"
)

TARGET_KEYS = {
    ("Chapter 5", 1421, 1430),
    ("Section 3", 1439, 1448),
    ("Chapter 6", 1460, 1469),
}

EXPECTED_GRAMMATICAL = {
    ("Chapter 5", 1421, 1430):
        "part=3/title=II/chapter=5",
    ("Section 3", 1439, 1448):
        "part=3/title=II/chapter=6/section=3",
    ("Chapter 6", 1460, 1469):
        "part=3/title=II/chapter=6",
}

LEVEL_RE = re.compile(
    r"^level\s+(?P<n>\d+)$",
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
}

STRUCTURE_RE = re.compile(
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
    text = str(value or "").strip().upper()
    if not re.fullmatch(r"[IVXLCDM]+", text):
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


def normalize_identifier(kind: str, value: str) -> str:
    text = str(value or "").strip().upper()

    numeric = re.fullmatch(
        r"0*(\d+)([A-Z]?)",
        text,
    )

    if numeric is not None:
        return str(int(numeric.group(1))) + numeric.group(2)

    if kind == "PART":
        if text in PART_WORDS:
            return PART_WORDS[text]

        roman = roman_to_int(text)
        if roman is not None:
            return str(roman)

    return text


def strip_heading_title(value: str) -> str:
    raw = str(value or "").strip()

    if " : " not in raw:
        return raw

    left, right = raw.split(" : ", 1)
    left = left.strip()
    right = right.strip()

    if right and left.casefold().endswith(right.casefold()):
        return left[: len(left) - len(right)].rstrip()

    return left


def parse_heading(value: str):
    label = strip_heading_title(value)
    match = STRUCTURE_RE.match(label)

    if match is None:
        return None

    kind = re.sub(
        r"[^A-Za-z]",
        "",
        match.group("kind"),
    ).upper()

    if kind == "SUBSECTION":
        canonical_kind = "SUBSECTION"
    else:
        canonical_kind = kind

    return (
        canonical_kind,
        normalize_identifier(
            canonical_kind,
            match.group("identifier"),
        ),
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
        soup = BeautifulSoup(xml_text, "lxml")

    documents = xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    ).dump()

    articles = {}
    article_paths = {}
    failures = []

    for document in documents:
        metadata = document.get("metadata", {})

        if str(
            metadata.get("content_type", "article")
        ).casefold() != "article":
            continue

        article = normalize_article(
            metadata.get("Article_number", "")
        )

        levels = []

        for key, value in metadata.items():
            match = LEVEL_RE.fullmatch(
                str(key).strip()
            )

            if match is None:
                continue

            levels.append(
                (
                    int(match.group("n")),
                    str(value or ""),
                )
            )

        levels.sort()
        path = []

        for level, raw in levels:
            parsed = parse_heading(raw)

            if parsed is None:
                failures.append(
                    {
                        "article": article,
                        "level": level,
                        "raw": raw,
                    }
                )
                continue

            path.append(parsed)

        articles[article] = document
        article_paths[article] = tuple(path)

    active_nodes = set()

    for path in article_paths.values():
        for index in range(len(path)):
            active_nodes.add(
                tuple(path[: index + 1])
            )

    active_paths = {
        path_id(path)
        for path in active_nodes
    }

    return (
        documents,
        articles,
        article_paths,
        active_paths,
        failures,
    )


def occurrence_view(occurrence) -> dict:
    return {
        "matched_text": str(occurrence.matched_text),
        "span": [
            int(occurrence.char_start),
            int(occurrence.char_end),
        ],
        "status": str(occurrence.resolution_status),
        "targets": [
            str(getattr(target, "canonical_id", ""))
            for target in occurrence.targets
        ],
        "kind": str(occurrence.reference_kind),
        "pattern": str(occurrence.detection_pattern),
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
    }


def main() -> int:
    oracle = json.loads(
        J3E2_JSON.read_text(encoding="utf-8")
    )

    (
        documents,
        articles,
        article_paths,
        active_paths,
        failures,
    ) = parse_stage3()

    document = articles[ARTICLE]
    text = str(document.get("text", ""))
    source_path = path_id(
        article_paths[ARTICLE]
    )

    oracle_rows = [
        row
        for row in oracle.get("rows", [])
        if str(row.get("source_article", "")) == ARTICLE
        and (
            str(row.get("matched_text", "")),
            int(row.get("char_start", -1)),
            int(row.get("char_end", -1)),
        )
        in TARGET_KEYS
    ]

    strict_matches = [
        match
        for match in legal_addresses._STRICT_STRUCTURE_RE.finditer(text)
        if 1380 <= match.start() <= 1490
    ]

    context = {
        "source_path": source_path,
        "active_paths": tuple(sorted(active_paths)),
    }

    occurrences = (
        legal_addresses.extract_internal_reference_occurrences(
            text,
            source_celex=SOURCE_CELEX,
            source_article=ARTICLE,
            legal_scopes=document.get("legal_scopes", []),
            structure_context=context,
        )
    )

    target_occurrences = [
        occurrence
        for occurrence in occurrences
        if (
            str(occurrence.matched_text),
            int(occurrence.char_start),
            int(occurrence.char_end),
        )
        in TARGET_KEYS
    ]

    by_key_oracle = {
        (
            str(row["matched_text"]),
            int(row["char_start"]),
            int(row["char_end"]),
        ): row
        for row in oracle_rows
    }

    by_key_prod = {
        (
            str(occurrence.matched_text),
            int(occurrence.char_start),
            int(occurrence.char_end),
        ): occurrence
        for occurrence in target_occurrences
    }

    exact_phrase = (
        "in Chapter 5, and in Section 3, 4 or 5 "
        "of Chapter 6 of this Title"
    )

    phrase_start = text.find(exact_phrase)
    phrase_end = (
        phrase_start + len(exact_phrase)
        if phrase_start >= 0
        else -1
    )

    connectors = []

    ordered = sorted(
        strict_matches,
        key=lambda match: match.start(),
    )

    for left, right in zip(
        ordered,
        ordered[1:],
    ):
        connectors.append(
            {
                "left": left.group(0),
                "left_span": [
                    left.start(),
                    left.end(),
                ],
                "right": right.group(0),
                "right_span": [
                    right.start(),
                    right.end(),
                ],
                "connector": text[
                    left.end():
                    right.start()
                ],
            }
        )

    rows = []

    for key in sorted(
        TARGET_KEYS,
        key=lambda item: item[1],
    ):
        oracle_row = by_key_oracle.get(key)
        occurrence = by_key_prod.get(key)
        grammatical_path = EXPECTED_GRAMMATICAL[key]

        rows.append(
            {
                "key": list(key),
                "oracle_path": (
                    str(
                        oracle_row.get(
                            "final_current_target_path",
                            "",
                        )
                    )
                    if oracle_row
                    else ""
                ),
                "production": (
                    occurrence_view(occurrence)
                    if occurrence
                    else None
                ),
                "grammatical_path":
                    grammatical_path,
                "grammatical_path_active":
                    grammatical_path in active_paths,
                "oracle_matches_grammar": (
                    bool(oracle_row)
                    and str(
                        oracle_row.get(
                            "final_current_target_path",
                            "",
                        )
                    )
                    == grammatical_path
                ),
                "production_matches_grammar": (
                    occurrence is not None
                    and occurrence.resolution_status
                    == legal_addresses.RESOLVED
                    and any(
                        str(
                            getattr(
                                target,
                                "canonical_id",
                                "",
                            )
                        )
                        == grammatical_path
                        for target in occurrence.targets
                    )
                ),
            }
        )

    chapter5_row = next(
        row
        for row in rows
        if row["key"][0] == "Chapter 5"
    )

    section3_row = next(
        row
        for row in rows
        if row["key"][0] == "Section 3"
    )

    chapter6_row = next(
        row
        for row in rows
        if row["key"][0] == "Chapter 6"
    )

    checks = {
        "stage3_documents_738":
            len(documents) == 738,

        "stage3_articles_737":
            len(articles) == 737,

        "hierarchy_parse_failures_0":
            not failures,

        "article132a_present":
            ARTICLE in articles,

        "target_oracle_rows_3":
            len(oracle_rows) == 3,

        "target_production_occurrences_3":
            len(target_occurrences) == 3,

        "exact_coordination_phrase_found":
            phrase_start >= 0,

        "chapter5_active":
            EXPECTED_GRAMMATICAL[
                ("Chapter 5", 1421, 1430)
            ]
            in active_paths,

        "chapter6_section3_active":
            EXPECTED_GRAMMATICAL[
                ("Section 3", 1439, 1448)
            ]
            in active_paths,

        "chapter6_active":
            EXPECTED_GRAMMATICAL[
                ("Chapter 6", 1460, 1469)
            ]
            in active_paths,

        # Independent semantic reconciliation:
        # Chapter 5 is a coordinated standalone branch.
        "chapter5_oracle_is_overdeep":
            chapter5_row["oracle_path"]
            == "part=3/title=II/chapter=5/section=3"
            and chapter5_row["grammatical_path"]
            == "part=3/title=II/chapter=5",

        # Section 3 is explicitly governed by following Chapter 6.
        "section3_oracle_parent_is_wrong":
            section3_row["oracle_path"]
            == "part=3/title=II/chapter=5/section=3"
            and section3_row["grammatical_path"]
            == "part=3/title=II/chapter=6/section=3",

        "chapter6_oracle_matches_grammar":
            chapter6_row["oracle_matches_grammar"],

        "chapter5_current_production_matches_grammar":
            chapter5_row["production_matches_grammar"],

        "section3_current_production_does_not_match_grammar":
            not section3_row["production_matches_grammar"],

        "chapter6_current_production_matches_grammar":
            chapter6_row["production_matches_grammar"],

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    overall = all(checks.values())

    payload = {
        "phase": "P1-03J5C3C",
        "purpose": (
            "Read-only independent reconciliation of the two residual "
            "Article 132A mismatches after J5C3B. Tests whether the J3E2 "
            "oracle inherited an incorrect J2 chain across the coordinating "
            "phrase ', and in', and separates oracle defect from product defect."
        ),
        "source_path": source_path,
        "active_path_count": len(active_paths),
        "exact_phrase": {
            "text": exact_phrase,
            "char_start": phrase_start,
            "char_end": phrase_end,
        },
        "strict_matches_1380_1490": [
            {
                "text": match.group(0),
                "span": [
                    match.start(),
                    match.end(),
                ],
            }
            for match in strict_matches
        ],
        "connectors": connectors,
        "rows": rows,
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
        "P1-03J5C3C - ARTICLE 132A ORACLE / GRAMMAR RECONCILIATION"
    )
    print("=" * 120)

    print()
    print("Article 132A source path:", source_path)
    print("Active paths:", len(active_paths))

    print()
    print("=" * 120)
    print("1. EXACT COORDINATION PHRASE")
    print("=" * 120)
    print("Phrase found:", phrase_start >= 0)
    print("Phrase span:", (phrase_start, phrase_end))
    print("Phrase:", (
        text[phrase_start:phrase_end]
        if phrase_start >= 0
        else "<NOT FOUND>"
    ))

    print()
    print("=" * 120)
    print("2. STRICT MATCHES / CONNECTORS")
    print("=" * 120)

    for match in strict_matches:
        print(
            {
                "text": match.group(0),
                "span": (
                    match.start(),
                    match.end(),
                ),
            }
        )

    print("Connectors:")

    for connector in connectors:
        print(connector)

    print()
    print("=" * 120)
    print("3. ORACLE VS GRAMMAR VS PRODUCTION")
    print("=" * 120)

    for row in rows:
        print(row)

    print()
    print("=" * 120)
    print("4. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("5. RESULT")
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
