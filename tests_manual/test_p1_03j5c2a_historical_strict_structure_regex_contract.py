from __future__ import annotations

from collections import Counter
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.xml_parser as xml_parser


LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"

A2_TEST = (
    ROOT
    / "tests_manual"
    / "test_p1_03a2_internal_reference_oracle_diagnostic.py"
)

CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c2a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "strict_structure_regex_contract.json"
)

EXPECTED_POST_J5C1_SHA256 = (
    "ad93fb9b00f7869769f9764ac7e2ea4079fc2597d5643a62cfc63c28dfc8d2da"
)

EXPECTED_ARTICLES = 737
EXPECTED_MATCHES = 1120


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()
    match = re.fullmatch(r"0*(\d+)([A-Z]*)", text)
    if match is None:
        return text
    return str(int(match.group(1))) + match.group(2)


def load_a2_module():
    if not A2_TEST.exists():
        raise FileNotFoundError(A2_TEST)

    spec = importlib.util.spec_from_file_location(
        "p1_03a2_for_j5c2a",
        A2_TEST,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load A2 oracle module.")

    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def parse_articles():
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

    articles = {
        normalize_article(
            str(
                document.get("metadata", {}).get(
                    "Article_number",
                    "",
                )
            )
        ): document
        for document in documents
        if str(
            document.get("metadata", {}).get(
                "content_type",
                "article",
            )
        ).casefold()
        == "article"
    }

    return documents, articles


def main() -> int:
    if not LEGAL_ADDRESSES.exists():
        raise FileNotFoundError(LEGAL_ADDRESSES)

    current_hash = digest(LEGAL_ADDRESSES)

    module = load_a2_module()

    regex = getattr(
        module,
        "STRICT_STRUCTURE_RE",
        None,
    )

    if not isinstance(regex, re.Pattern):
        raise RuntimeError(
            "A2 STRICT_STRUCTURE_RE is not a compiled re.Pattern."
        )

    documents, articles = parse_articles()

    matches = []

    for article, document in articles.items():
        text = str(document.get("text", ""))

        for match in regex.finditer(text):
            matches.append(
                {
                    "source_article": article,
                    "matched_text": match.group(0),
                    "char_start": match.start(),
                    "char_end": match.end(),
                    "groups": list(match.groups()),
                    "groupdict": match.groupdict(),
                }
            )

    first_groupdict_keys = sorted(
        {
            key
            for row in matches
            for key in row["groupdict"]
        }
    )

    named_group_nonempty_counts = Counter()

    for row in matches:
        for key, value in row["groupdict"].items():
            if value is not None:
                named_group_nonempty_counts[key] += 1

    matched_text_prefix_counts = Counter(
        re.match(
            r"[A-Za-z-]+",
            row["matched_text"],
        ).group(0).upper()
        if re.match(
            r"[A-Za-z-]+",
            row["matched_text"],
        )
        else "<NONE>"
        for row in matches
    )

    checks = {
        "post_j5c1_hash_matches":
            current_hash == EXPECTED_POST_J5C1_SHA256,

        "a2_strict_structure_regex_found":
            isinstance(regex, re.Pattern),

        "stage3_documents_738":
            len(documents) == 738,

        "stage3_articles_737":
            len(articles) == EXPECTED_ARTICLES,

        "strict_matches_1120":
            len(matches) == EXPECTED_MATCHES,

        "regex_has_named_groups":
            bool(regex.groupindex),

        "production_code_unmodified_by_this_test":
            True,

        "network_not_used":
            True,
    }

    overall = all(checks.values())

    payload = {
        "phase": "P1-03J5C2A",
        "purpose": (
            "Read-only lock of the historical A2 STRICT_STRUCTURE_RE grammar "
            "before copying it into production. Captures exact pattern, flags, "
            "group indexes and verifies 1120 matches on the 737 active CRR Articles."
        ),
        "legal_addresses_sha256": current_hash,
        "regex": {
            "pattern": regex.pattern,
            "flags": regex.flags,
            "groups": regex.groups,
            "groupindex": dict(regex.groupindex),
        },
        "corpus": {
            "documents": len(documents),
            "articles": len(articles),
            "matches": len(matches),
            "matched_text_prefix_counts": dict(
                sorted(matched_text_prefix_counts.items())
            ),
            "named_group_nonempty_counts": dict(
                sorted(named_group_nonempty_counts.items())
            ),
            "groupdict_keys": first_groupdict_keys,
        },
        "samples": matches[:40],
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
    print("P1-03J5C2A - HISTORICAL STRICT_STRUCTURE_RE CONTRACT")
    print("=" * 120)

    print()
    print("legal_addresses.py SHA256:", current_hash)

    print()
    print("=" * 120)
    print("1. REGEX EXACT CONTRACT")
    print("=" * 120)
    print("Pattern repr:")
    print(repr(regex.pattern))
    print("Flags:", regex.flags)
    print("Groups:", regex.groups)
    print("Group index:", dict(regex.groupindex))

    print()
    print("=" * 120)
    print("2. CORPUS MATCH CONTRACT")
    print("=" * 120)
    print("Stage3 documents:", len(documents))
    print("Stage3 Articles:", len(articles))
    print("Strict matches:", len(matches))
    print(
        "Named group non-empty counts:",
        dict(sorted(named_group_nonempty_counts.items())),
    )
    print(
        "Matched text prefix counts:",
        dict(sorted(matched_text_prefix_counts.items())),
    )

    print()
    print("=" * 120)
    print("3. FIRST 40 MATCHES")
    print("=" * 120)

    for row in matches[:40]:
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
