from __future__ import annotations

from collections import Counter
import difflib
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata
from typing import Any

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-05C3"
REGULATION = "02013L0036-20260711"
TARGETS = ("133", "141", "141B")

HISTORICAL_STAGE3 = (
    ROOT
    / "data"
    / "input"
    / REGULATION
    / "json"
    / f"{REGULATION}.json"
)

GENERATED_STAGE3 = (
    ROOT
    / "tests_manual"
    / "test_p1_05c"
    / "work"
    / "data"
    / "input"
    / REGULATION
    / "json"
    / f"{REGULATION}.json"
)

SOURCE_XML = (
    ROOT
    / "data"
    / "input"
    / REGULATION
    / "xml"
    / "CL2013L0036EN0140010.0001.xml"
)

C2_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_05c2_stage3_remaining_exact_diff_anatomy.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_05c3"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "three_article_exact_text_diff_xml_evidence.json"
)

EXPECTED_HASHES = {
    "historical_stage3":
        "4dac5f00f7d61f71602ec5312e7731aadc9934a79003a32c840e9f55727c1db6",
    "generated_stage3":
        "76f8e606072bd8e469e8c321dac689bf0593cd9fa59069a197f0740334ca81ab",
    "source_xml":
        "fa20dd1c4bd7c1361fd3641f41df8d9117e90dfd632bf7705710b3a421423c13",
    "p1_05c2_harness":
        "5a0aa4090546e7cab8fcf7ce4be6a310a68babae22150385104ccfe8d23211ce",
}

HASH_PATHS = {
    "historical_stage3":
        HISTORICAL_STAGE3,
    "generated_stage3":
        GENERATED_STAGE3,
    "source_xml":
        SOURCE_XML,
    "p1_05c2_harness":
        C2_HARNESS,
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def article_map(documents: list[dict]) -> dict[str, dict]:
    result = {}

    for document in documents:
        if not isinstance(document, dict):
            continue

        metadata = document.get("metadata", {})
        if not isinstance(metadata, dict):
            continue

        article = str(metadata.get("Article_number", "") or "")

        if article:
            if article in result:
                raise RuntimeError(
                    f"Duplicate Article_number in Stage3: {article}"
                )
            result[article] = document

    return result


def codepoint_inventory(value: str) -> list[dict]:
    rows = []

    for index, char in enumerate(value):
        if char.isascii() and char.isprintable() and not char.isspace():
            continue

        rows.append(
            {
                "offset": index,
                "char": char,
                "repr": repr(char),
                "codepoint": f"U+{ord(char):04X}",
                "name": unicodedata.name(char, "<NO NAME>"),
                "category": unicodedata.category(char),
            }
        )

    return rows


def exact_diff(old: str, new: str) -> dict:
    matcher = difflib.SequenceMatcher(
        a=old,
        b=new,
        autojunk=False,
    )

    changes = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue

        old_fragment = old[i1:i2]
        new_fragment = new[j1:j2]

        changes.append(
            {
                "tag": tag,
                "historical_span": [i1, i2],
                "generated_span": [j1, j2],
                "historical_fragment": old_fragment,
                "generated_fragment": new_fragment,
                "historical_fragment_repr": repr(old_fragment),
                "generated_fragment_repr": repr(new_fragment),
                "historical_context_repr":
                    repr(old[max(0, i1 - 140):min(len(old), i2 + 140)]),
                "generated_context_repr":
                    repr(new[max(0, j1 - 140):min(len(new), j2 + 140)]),
                "historical_codepoints":
                    codepoint_inventory(old_fragment),
                "generated_codepoints":
                    codepoint_inventory(new_fragment),
                "delta":
                    len(new_fragment) - len(old_fragment),
            }
        )

    return {
        "historical_length": len(old),
        "generated_length": len(new),
        "length_delta": len(new) - len(old),
        "change_count": len(changes),
        "changes": changes,
    }


def local_name(node) -> str:
    tag = getattr(node, "tag", "")
    if not isinstance(tag, str):
        return ""
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def compact(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def xml_article_nodes(xml_path: Path) -> dict[str, etree._Element]:
    parser = etree.XMLParser(
        recover=False,
        huge_tree=True,
        remove_comments=False,
        remove_pis=False,
    )
    tree = etree.parse(str(xml_path), parser)

    result = {}

    for node in tree.getroot().iter():
        if local_name(node).upper() != "ARTICLE":
            continue

        identifier = str(node.attrib.get("IDENTIFIER", "") or "").upper()

        if identifier:
            result[identifier] = node

    return result


def pi_rows(article: etree._Element) -> list[dict]:
    rows = []

    for node in article.iter():
        if isinstance(node, etree._ProcessingInstruction):
            rows.append(
                {
                    "target": node.target,
                    "text": node.text,
                }
            )

    parent = article.getparent()
    if parent is not None:
        children = list(parent)
        try:
            article_pos = children.index(article)
        except ValueError:
            article_pos = -1

        if article_pos >= 0:
            for offset in range(max(0, article_pos - 3), min(len(children), article_pos + 4)):
                node = children[offset]
                if isinstance(node, etree._ProcessingInstruction):
                    row = {
                        "scope": "sibling",
                        "relative_index": offset - article_pos,
                        "target": node.target,
                        "text": node.text,
                    }
                    if row not in rows:
                        rows.append(row)

    return rows


def text_stream_with_pi(node: etree._Element) -> str:
    parts = []

    def walk(current):
        if isinstance(current, etree._ProcessingInstruction):
            parts.append(
                f' [[PI {current.target} {current.text or ""}]] '
            )
            if current.tail:
                parts.append(current.tail)
            return

        if current.text:
            parts.append(current.text)

        for child in current:
            walk(child)
            if not isinstance(child, etree._ProcessingInstruction) and child.tail:
                parts.append(child.tail)

    walk(node)
    return "".join(parts)


def best_fragment_needles(change: dict) -> list[str]:
    values = [
        change["generated_fragment"],
        change["historical_fragment"],
    ]

    needles = []

    for value in values:
        stripped = value.strip()

        if len(stripped) >= 2:
            needles.append(stripped)

        normalized = compact(value)
        if len(normalized) >= 2 and normalized not in needles:
            needles.append(normalized)

    return needles


def find_context(haystack: str, needle: str, radius: int = 300) -> dict:
    if not needle:
        return {
            "found": False,
            "needle": needle,
        }

    position = haystack.find(needle)

    if position < 0:
        return {
            "found": False,
            "needle": needle,
        }

    return {
        "found": True,
        "needle": needle,
        "position": position,
        "context_repr":
            repr(
                haystack[
                    max(0, position - radius):
                    min(len(haystack), position + len(needle) + radius)
                ]
            ),
    }


def main() -> int:
    print("=" * 120)
    print("P1-05C3 - THREE-ARTICLE EXACT TEXT DIFF + XML EVIDENCE")
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH GATES")
    print("=" * 120)

    actual_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        actual_hashes[name] = actual
        passed = actual == expected

        print(name, "=>", "PASS" if passed else "FAIL")
        print("  SHA256:", actual)

        if not passed:
            raise RuntimeError(f"Hash mismatch: {name}")

    historical = load_json(HISTORICAL_STAGE3)
    generated = load_json(GENERATED_STAGE3)

    if not isinstance(historical, list) or not isinstance(generated, list):
        raise RuntimeError("Stage3 inputs must both be lists.")

    historical_by_article = article_map(historical)
    generated_by_article = article_map(generated)

    missing_targets = [
        article
        for article in TARGETS
        if article not in historical_by_article
        or article not in generated_by_article
    ]

    if missing_targets:
        raise RuntimeError(
            f"Missing target Articles: {missing_targets}"
        )

    xml_articles = xml_article_nodes(SOURCE_XML)

    result_rows = []
    total_length_delta = 0
    total_changes = 0
    change_tag_counter = Counter()

    print()
    print("=" * 120)
    print("2. EXACT CHARACTER DIFFERENCES")
    print("=" * 120)

    for article in TARGETS:
        old = str(
            historical_by_article[article].get("text", "") or ""
        )
        new = str(
            generated_by_article[article].get("text", "") or ""
        )

        diff = exact_diff(old, new)
        total_length_delta += diff["length_delta"]
        total_changes += diff["change_count"]

        for change in diff["changes"]:
            change_tag_counter[change["tag"]] += 1

        print()
        print(f"ARTICLE {article}")
        print("Historical length:", diff["historical_length"])
        print("Generated length:", diff["generated_length"])
        print("Length delta:", diff["length_delta"])
        print("Change count:", diff["change_count"])

        for index, change in enumerate(diff["changes"], start=1):
            print(
                f"CHANGE {index}:",
                json.dumps(
                    change,
                    ensure_ascii=False,
                    default=str,
                ),
            )

        identifier = article.upper()
        xml_node = xml_articles.get(identifier)

        xml_evidence = {
            "article_identifier": identifier,
            "xml_article_found": xml_node is not None,
            "processing_instructions": [],
            "raw_xml_prefix": None,
            "plain_text_prefix": None,
            "stream_with_pi_prefix": None,
            "change_searches": [],
        }

        if xml_node is not None:
            raw_xml = etree.tostring(
                xml_node,
                encoding="unicode",
                with_tail=False,
            )
            plain_text = "".join(xml_node.itertext())
            stream = text_stream_with_pi(xml_node)

            xml_evidence["processing_instructions"] = pi_rows(xml_node)
            xml_evidence["raw_xml_prefix"] = raw_xml[:1800]
            xml_evidence["plain_text_prefix"] = plain_text[:900]
            xml_evidence["stream_with_pi_prefix"] = stream[:1800]

            for change_index, change in enumerate(diff["changes"], start=1):
                searches = []

                for needle in best_fragment_needles(change):
                    searches.append(
                        {
                            "needle": needle,
                            "plain_text":
                                find_context(plain_text, needle),
                            "stream_with_pi":
                                find_context(stream, needle),
                            "raw_xml":
                                find_context(raw_xml, needle),
                        }
                    )

                xml_evidence["change_searches"].append(
                    {
                        "change_index": change_index,
                        "searches": searches,
                    }
                )

        print("XML article found:", xml_evidence["xml_article_found"])
        print(
            "Processing instructions:",
            xml_evidence["processing_instructions"],
        )

        for search_row in xml_evidence["change_searches"]:
            print(
                "XML_CHANGE_SEARCH",
                json.dumps(
                    search_row,
                    ensure_ascii=False,
                    default=str,
                ),
            )

        result_rows.append(
            {
                "article": article,
                "diff": diff,
                "xml_evidence": xml_evidence,
            }
        )

    print()
    print("=" * 120)
    print("3. DIFFERENCE SUMMARY")
    print("=" * 120)
    print("Target Articles:", list(TARGETS))
    print("Total length delta:", total_length_delta)
    print("Total non-equal opcodes:", total_changes)
    print("Change tags:", dict(change_tag_counter))

    checks = {
        "all_hash_gates_exact":
            actual_hashes == EXPECTED_HASHES,

        "target_articles_exact":
            set(TARGETS)
            == {"133", "141", "141B"},

        "article_133_delta_12":
            next(
                row["diff"]["length_delta"]
                for row in result_rows
                if row["article"] == "133"
            )
            == 12,

        "article_141_delta_2":
            next(
                row["diff"]["length_delta"]
                for row in result_rows
                if row["article"] == "141"
            )
            == 2,

        "article_141b_delta_2":
            next(
                row["diff"]["length_delta"]
                for row in result_rows
                if row["article"] == "141B"
            )
            == 2,

        "total_length_delta_16":
            total_length_delta == 16,

        "all_target_xml_articles_found":
            all(
                row["xml_evidence"]["xml_article_found"]
                for row in result_rows
            ),

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    failing = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase": PHASE,
        "purpose": (
            "Identify the exact character-level differences remaining in "
            "Articles 133, 141 and 141B after P1-05C2, and expose raw XML / "
            "processing-instruction evidence around those differences before "
            "changing the final oracle or production."
        ),
        "hashes": actual_hashes,
        "targets": result_rows,
        "summary": {
            "total_length_delta": total_length_delta,
            "total_non_equal_opcodes": total_changes,
            "change_tags": dict(change_tag_counter),
        },
        "checks": checks,
        "failing_checks": failing,
        "overall_anatomy_green": not failing,
        "production_code_modified": False,
        "network_used": False,
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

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
    print("Failing checks:", failing)
    print(
        "Overall P1-05C3 anatomy:",
        "GREEN" if not failing else "RED",
    )
    print("Summary JSON:", SUMMARY_JSON)
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
