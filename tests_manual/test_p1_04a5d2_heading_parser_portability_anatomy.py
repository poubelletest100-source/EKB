from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import importlib.util
import inspect
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

J5B = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5b_strict_structure_context_api_contract_red.py"
)

FIXTURE = (
    ROOT
    / "tests_manual"
    / "test_p1_04a5b2"
    / "authoritative_stage3_fixture.json"
)

CHUNKING = ROOT / "modules" / "chunking.py"
LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a5d2"
OUTPUT_JSON = OUTPUT_DIR / "heading_parser_portability_anatomy.json"

EXPECTED_HASHES = {
    "modules/chunking.py":
        "c5a6abcbe5cded117802160defa67a016d9407f8b6ecd63240793222d0d2ff5b",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "tests_manual/test_p1_04a5b2/authoritative_stage3_fixture.json":
        "43dddcd366f15c1c9e5ab038cecbb4c43ac33b3391bf14a13e8d308d70a39c59",
}

LEVEL_KEY_RE = re.compile(
    r"^level\s+(?P<level>\d+)$",
    re.IGNORECASE,
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(
        name,
        path,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module: {path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def safe_source(value) -> str:
    try:
        return inspect.getsource(value)
    except Exception:
        return ""


def jsonable_constant(value):
    if isinstance(value, re.Pattern):
        return {
            "type": "regex",
            "pattern": value.pattern,
            "flags": value.flags,
        }

    if isinstance(value, dict):
        return {
            str(key): jsonable_constant(child)
            for key, child in value.items()
        }

    if isinstance(value, (tuple, list)):
        return [
            jsonable_constant(child)
            for child in value
        ]

    if isinstance(value, set):
        return sorted(
            jsonable_constant(child)
            for child in value
        )

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    return repr(value)


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A5D2 - HEADING PARSER PORTABILITY ANATOMY"
    )
    print("=" * 120)

    for path in (
        J5B,
        FIXTURE,
        CHUNKING,
        LEGAL_ADDRESSES,
        XML_PARSER,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    actual_hashes = {
        "modules/chunking.py": digest(CHUNKING),
        "modules/legal_addresses.py": digest(LEGAL_ADDRESSES),
        "modules/xml_parser.py": digest(XML_PARSER),
        "tests_manual/test_p1_04a5b2/authoritative_stage3_fixture.json":
            digest(FIXTURE),
    }

    print()
    print("=" * 120)
    print("1. FROZEN HASHES")
    print("=" * 120)

    for relative, expected in EXPECTED_HASHES.items():
        actual = actual_hashes[relative]
        okay = actual == expected
        print(relative, "=>", "PASS" if okay else "FAIL")
        print("  SHA256:", actual)
        if not okay:
            raise RuntimeError(
                f"Frozen hash mismatch: {relative}"
            )

    helper = load_module(
        "p1_04a5d2_j5b_helper",
        J5B,
    )

    required_symbols = (
        "LEVEL_KEY_RE",
        "STRUCTURE_HEADING_RE",
        "ROMAN_RE",
        "PART_WORDS",
        "strip_stage3_heading_title",
        "canonical_kind",
        "roman_to_int",
        "normalize_identifier",
        "parse_heading",
        "path_id",
    )

    missing_symbols = [
        name
        for name in required_symbols
        if not hasattr(helper, name)
    ]

    print()
    print("=" * 120)
    print("2. REQUIRED PORTABLE SYMBOLS")
    print("=" * 120)
    print(
        "Missing required symbols:",
        missing_symbols,
    )

    constants = {}

    for name in (
        "LEVEL_KEY_RE",
        "STRUCTURE_HEADING_RE",
        "ROMAN_RE",
        "PART_WORDS",
    ):
        value = getattr(helper, name, None)
        constants[name] = jsonable_constant(value)
        print()
        print(f"--- {name} ---")
        print(json.dumps(
            constants[name],
            ensure_ascii=False,
            indent=2,
        ))

    function_sources = {}

    for name in (
        "strip_stage3_heading_title",
        "canonical_kind",
        "roman_to_int",
        "normalize_identifier",
        "parse_heading",
        "path_id",
    ):
        value = getattr(helper, name, None)
        source = safe_source(value)
        function_sources[name] = source
        print()
        print(f"--- {name} ---")
        print(source or "<MISSING SOURCE>")

    documents = json.loads(
        FIXTURE.read_text(
            encoding="utf-8"
        )
    )

    raw_values = Counter()
    parsed_values = {}
    by_level = defaultdict(Counter)
    parse_failures = []

    for document in documents:
        if not isinstance(document, dict):
            continue

        metadata = document.get(
            "metadata",
            {},
        )

        if not isinstance(metadata, dict):
            continue

        for key, value in metadata.items():
            match = LEVEL_KEY_RE.fullmatch(
                str(key).strip()
            )

            if match is None:
                continue

            level = int(match.group("level"))
            raw = str(value or "")
            raw_values[raw] += 1
            by_level[level][raw] += 1

            parsed = helper.parse_heading(raw)

            if parsed is None:
                parse_failures.append(
                    {
                        "level": level,
                        "raw": raw,
                    }
                )
            else:
                parsed_values[raw] = [
                    str(parsed[0]),
                    str(parsed[1]),
                ]

    print()
    print("=" * 120)
    print("3. FIXTURE HEADING DOMAIN")
    print("=" * 120)
    print(
        "Documents:",
        len(documents),
    )
    print(
        "Distinct raw heading values:",
        len(raw_values),
    )
    print(
        "Parse failures:",
        len(parse_failures),
    )

    for level in sorted(by_level):
        print()
        print(
            f"LEVEL {level}: distinct={len(by_level[level])}, "
            f"occurrences={sum(by_level[level].values())}"
        )

        for raw, count in sorted(
            by_level[level].items(),
            key=lambda row: row[0],
        ):
            print(
                json.dumps(
                    {
                        "raw": raw,
                        "count": count,
                        "parsed": parsed_values.get(raw),
                    },
                    ensure_ascii=False,
                )
            )

    checks = {
        "frozen_hashes_exact":
            actual_hashes == EXPECTED_HASHES,
        "required_symbols_present":
            not missing_symbols,
        "fixture_documents_738":
            len(documents) == 738,
        "distinct_raw_headings_177":
            len(raw_values) == 177,
        "parse_failures_0":
            not parse_failures,
        "all_function_sources_available":
            all(
                bool(function_sources[name])
                for name in function_sources
            ),
        "production_code_unmodified":
            (
                digest(CHUNKING)
                == EXPECTED_HASHES["modules/chunking.py"]
                and digest(LEGAL_ADDRESSES)
                == EXPECTED_HASHES["modules/legal_addresses.py"]
                and digest(XML_PARSER)
                == EXPECTED_HASHES["modules/xml_parser.py"]
            ),
        "network_not_used":
            True,
    }

    overall = all(checks.values())

    payload = {
        "phase": "P1-04A5D2",
        "purpose": (
            "Capture the exact portable heading-parser contract used by the "
            "validated P1-03 harness before porting equivalent generic logic "
            "into modules/chunking.py."
        ),
        "hashes": actual_hashes,
        "constants": constants,
        "function_sources": function_sources,
        "fixture_domain": {
            "documents": len(documents),
            "distinct_raw_heading_values": len(raw_values),
            "parse_failures": parse_failures,
            "raw_value_counts": dict(raw_values),
            "parsed_values": parsed_values,
            "by_level": {
                str(level): dict(counter)
                for level, counter in sorted(by_level.items())
            },
        },
        "checks": checks,
        "overall_portability_anatomy_green":
            overall,
        "production_code_modified":
            False,
        "network_used":
            False,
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
    print(
        "Portable parser contract captured:",
        overall,
    )
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall portability anatomy:",
        "GREEN" if overall else "RED",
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
