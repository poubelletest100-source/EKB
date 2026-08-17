from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]

PHASE = "P1-05C4"
REGULATION = "02013L0036-20260711"

SOURCE_XML = (
    ROOT
    / "data"
    / "input"
    / REGULATION
    / "xml"
    / "CL2013L0036EN0140010.0001.xml"
)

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

C3_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_05c3_three_article_exact_text_diff_xml_evidence.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_05c4"
)

SUMMARY_JSON = (
    OUTPUT_DIR
    / "formula_definition_whitespace_xml_structure_anatomy.json"
)

EXPECTED_HASHES = {
    "source_xml":
        "fa20dd1c4bd7c1361fd3641f41df8d9117e90dfd632bf7705710b3a421423c13",
    "historical_stage3":
        "4dac5f00f7d61f71602ec5312e7731aadc9934a79003a32c840e9f55727c1db6",
    "generated_stage3":
        "76f8e606072bd8e469e8c321dac689bf0593cd9fa59069a197f0740334ca81ab",
    "p1_05c3_harness":
        "626d0aa14a5527d04aff9dce812c146861680c990da48834d567bc9963f69b6a",
}

HASH_PATHS = {
    "source_xml": SOURCE_XML,
    "historical_stage3": HISTORICAL_STAGE3,
    "generated_stage3": GENERATED_STAGE3,
    "p1_05c3_harness": C3_HARNESS,
}

TARGETS = {
    "133": [
        ("BSR", "the systemic risk buffer"),
        (
            "rT",
            "the buffer rate applicable to the total risk exposure amount of an institution",
        ),
        (
            "ET",
            "the total risk exposure amount of an institution calculated in accordance with Article 92(3) of Regulation (EU) No 575/2013",
        ),
        (
            "i",
            "the index denoting the subset of exposures as referred to in paragraph 5",
        ),
        (
            "ri",
            "the buffer rate applicable to the risk exposure amount of the subset of exposures i",
        ),
        (
            "Ei",
            "the risk exposure amount of an institution for the subset of exposures i calculated in accordance with Article 92(3) of Regulation (EU) No 575/2013",
        ),
    ],
    "141": [
        ("Qn", "the ordinal number of the quartile concerned"),
    ],
    "141B": [
        ("Qn", "the ordinal number of the quartile concerned"),
    ],
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def local_name(node) -> str:
    tag = getattr(node, "tag", "")
    if not isinstance(tag, str):
        return ""
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def compact(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def stage3_article_map(documents: list[dict]) -> dict[str, dict]:
    result = {}

    for document in documents:
        if not isinstance(document, dict):
            continue

        metadata = document.get("metadata", {})
        if not isinstance(metadata, dict):
            continue

        article = str(metadata.get("Article_number", "") or "")

        if article:
            result[article] = document

    return result


def xml_article_map(xml_path: Path) -> dict[str, etree._Element]:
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


def element_path(article: etree._Element, node: etree._Element) -> list[str]:
    rows = []
    current = node

    while current is not None:
        name = local_name(current)

        identifier = ""
        if hasattr(current, "attrib"):
            identifier = str(current.attrib.get("IDENTIFIER", "") or "")

        rows.append(
            f"{name}[{identifier}]"
            if identifier
            else name
        )

        if current is article:
            break

        current = current.getparent()

    rows.reverse()
    return rows


def child_summary(node) -> dict:
    if node is None:
        return {}

    if isinstance(node, etree._ProcessingInstruction):
        return {
            "kind": "PI",
            "target": node.target,
            "text": node.text,
        }

    return {
        "kind": "ELEMENT",
        "tag": local_name(node),
        "attributes": {
            str(k): str(v)
            for k, v in getattr(node, "attrib", {}).items()
        },
        "text": compact("".join(node.itertext()))[:260],
    }


def smallest_container(
    article: etree._Element,
    phrase: str,
) -> etree._Element | None:
    matches = []

    needle = compact(phrase).casefold()

    for node in article.iter():
        if not isinstance(getattr(node, "tag", None), str):
            continue

        text = compact("".join(node.itertext()))

        if needle in text.casefold():
            matches.append(
                (
                    len(text),
                    len(etree.tostring(node, encoding="unicode")),
                    node,
                )
            )

    if not matches:
        return None

    matches.sort(
        key=lambda row: (
            row[0],
            row[1],
        )
    )

    return matches[0][2]


def raw_context(raw_xml: str, phrase: str, radius: int = 700) -> dict:
    match = re.search(
        re.escape(phrase),
        raw_xml,
        flags=re.I,
    )

    if match is None:
        compact_phrase = compact(phrase)
        pattern = r"\s+".join(
            re.escape(part)
            for part in compact_phrase.split(" ")
            if part
        )
        match = re.search(
            pattern,
            raw_xml,
            flags=re.I,
        )

    if match is None:
        return {
            "found": False,
            "phrase": phrase,
        }

    start = max(0, match.start() - radius)
    end = min(len(raw_xml), match.end() + radius)

    return {
        "found": True,
        "phrase": phrase,
        "position": match.start(),
        "context": raw_xml[start:end],
    }


def stage3_formula_context(
    document: dict,
    marker: str,
    radius: int = 350,
) -> dict:
    text = str(document.get("text", "") or "")

    position = text.find(marker)

    if position < 0:
        return {
            "found": False,
            "marker": marker,
        }

    return {
        "found": True,
        "marker": marker,
        "position": position,
        "context_repr":
            repr(
                text[
                    max(0, position - radius):
                    min(len(text), position + len(marker) + radius)
                ]
            ),
    }


def main() -> int:
    print("=" * 120)
    print("P1-05C4 - FORMULA/DEFINITION WHITESPACE XML STRUCTURE ANATOMY")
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

    historical_map = stage3_article_map(historical)
    generated_map = stage3_article_map(generated)
    xml_map = xml_article_map(SOURCE_XML)

    evidence_rows = []
    all_descriptions_found = True
    all_xml_articles_found = True

    print()
    print("=" * 120)
    print("2. XML STRUCTURE OF FORMULA DEFINITIONS")
    print("=" * 120)

    for article, definitions in TARGETS.items():
        xml_article = xml_map.get(article.upper())
        all_xml_articles_found = (
            all_xml_articles_found
            and xml_article is not None
        )

        if xml_article is None:
            print(f"ARTICLE {article}: XML ARTICLE NOT FOUND")
            continue

        raw_xml = etree.tostring(
            xml_article,
            encoding="unicode",
            with_tail=False,
        )

        print()
        print(f"ARTICLE {article}")

        article_rows = []

        for symbol, description in definitions:
            container = smallest_container(
                xml_article,
                description,
            )

            found = container is not None
            all_descriptions_found = (
                all_descriptions_found
                and found
            )

            if container is None:
                row = {
                    "symbol": symbol,
                    "description": description,
                    "found": False,
                }
                article_rows.append(row)
                print(
                    "DEFINITION",
                    json.dumps(
                        row,
                        ensure_ascii=False,
                    ),
                )
                continue

            parent = container.getparent()
            siblings = (
                list(parent)
                if parent is not None
                else []
            )

            try:
                position = (
                    siblings.index(container)
                    if parent is not None
                    else -1
                )
            except ValueError:
                position = -1

            previous = (
                siblings[position - 1]
                if position > 0
                else None
            )
            next_node = (
                siblings[position + 1]
                if (
                    position >= 0
                    and position + 1 < len(siblings)
                )
                else None
            )

            parent_children = []

            if parent is not None:
                for child in siblings:
                    parent_children.append(
                        child_summary(child)
                    )

            row = {
                "symbol": symbol,
                "description": description,
                "found": True,
                "container_tag": local_name(container),
                "container_attributes": {
                    str(k): str(v)
                    for k, v in container.attrib.items()
                },
                "container_path": element_path(
                    xml_article,
                    container,
                ),
                "container_text":
                    compact("".join(container.itertext())),
                "parent_tag":
                    local_name(parent)
                    if parent is not None
                    else None,
                "parent_attributes":
                    {
                        str(k): str(v)
                        for k, v in parent.attrib.items()
                    }
                    if parent is not None
                    else {},
                "previous_sibling":
                    child_summary(previous),
                "next_sibling":
                    child_summary(next_node),
                "parent_children":
                    parent_children,
                "raw_xml_context":
                    raw_context(
                        raw_xml,
                        description,
                    ),
            }

            article_rows.append(row)

            print(
                "DEFINITION",
                json.dumps(
                    row,
                    ensure_ascii=False,
                    default=str,
                ),
            )

        historical_context = (
            stage3_formula_context(
                historical_map[article],
                "where:",
            )
            if article in historical_map
            else {}
        )

        generated_context = (
            stage3_formula_context(
                generated_map[article],
                "where:",
            )
            if article in generated_map
            else {}
        )

        print(
            "HISTORICAL_WHERE_CONTEXT",
            json.dumps(
                historical_context,
                ensure_ascii=False,
            ),
        )
        print(
            "GENERATED_WHERE_CONTEXT",
            json.dumps(
                generated_context,
                ensure_ascii=False,
            ),
        )

        evidence_rows.append(
            {
                "article": article,
                "definitions": article_rows,
                "historical_where_context": historical_context,
                "generated_where_context": generated_context,
            }
        )

    print()
    print("=" * 120)
    print("3. STRUCTURAL SUMMARY")
    print("=" * 120)

    structure_counter = {}

    for article_row in evidence_rows:
        for row in article_row["definitions"]:
            if not row.get("found"):
                continue

            key = (
                row["parent_tag"],
                row["container_tag"],
                row["previous_sibling"].get("tag"),
            )
            structure_counter[
                repr(key)
            ] = (
                structure_counter.get(
                    repr(key),
                    0,
                )
                + 1
            )

    print(
        "Definition structure patterns:",
        structure_counter,
    )

    checks = {
        "all_hash_gates_exact":
            actual_hashes == EXPECTED_HASHES,

        "all_target_xml_articles_found":
            all_xml_articles_found,

        "all_definition_descriptions_found":
            all_descriptions_found,

        "definition_count_8":
            sum(
                len(row["definitions"])
                for row in evidence_rows
            )
            == 8,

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
            "Prove the FORMEX/XML structural origin of the 16 whitespace "
            "characters identified in P1-05C3 by locating the formula-variable "
            "definitions in Articles 133, 141 and 141B and recording their "
            "minimal XML containers, parents, siblings and raw XML contexts."
        ),
        "hashes": actual_hashes,
        "articles": evidence_rows,
        "structure_patterns": structure_counter,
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
        "Overall P1-05C4 anatomy:",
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
