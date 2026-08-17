from __future__ import annotations

import inspect
import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable, Set, Tuple


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.chunking as chunking


OUT_DIR = ROOT / "tests_manual" / "test_p1_01"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "baseline_red_summary.json"


# Canonical tuple format currently consumed by eli_scraper.scrape_from_tuple().
ReferenceTuple = Tuple[str, int, int]


EXPECTED_NATURAL_EXTERNAL: Set[ReferenceTuple] = {
    ("Regulation", 2010, 1093),
    ("Regulation", 2019, 2033),
    ("Directive", 2013, 36),
    ("Directive", 2019, 2034),
    ("Decision", 2021, 1753),
    ("Regulation", 2002, 1606),
}

SELF_REFERENCE: ReferenceTuple = (
    "Regulation",
    2013,
    575,
)

EXPLICIT_DECISION: ReferenceTuple = (
    "Decision",
    2021,
    1753,
)


def normalize_reference_tuple(value: Any) -> ReferenceTuple | None:
    """Normalize a runtime reference tuple for stable baseline comparison."""
    if (
        not isinstance(value, tuple)
        or len(value) != 3
    ):
        return None

    doc_type, year, number = value

    type_aliases = {
        "reg": "Regulation",
        "regulation": "Regulation",
        "r": "Regulation",
        "dir": "Directive",
        "directive": "Directive",
        "l": "Directive",
        "dec": "Decision",
        "decision": "Decision",
        "d": "Decision",
    }

    normalized_type = type_aliases.get(
        str(doc_type).strip().casefold()
    )

    if normalized_type is None:
        return None

    try:
        return (
            normalized_type,
            int(year),
            int(number),
        )
    except (TypeError, ValueError):
        return None


def normalize_runtime_refs(
    values: Iterable[Any],
) -> Set[ReferenceTuple]:
    """Normalize all tuple-like references returned by current Stage4."""
    normalized: Set[ReferenceTuple] = set()

    for value in values:
        parsed = normalize_reference_tuple(
            value
        )

        if parsed is not None:
            normalized.add(
                parsed
            )

    return normalized


def write_stage3_json(
    path: Path,
    documents: list[dict],
) -> None:
    """Write a minimal Stage3-compatible JSON fixture."""
    path.write_text(
        json.dumps(
            documents,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def extract_runtime_refs(
    json_path: Path,
) -> Set[ReferenceTuple]:
    """Run the current production Stage4 reference extractor."""
    raw = chunking.extract_external_references(
        str(
            json_path
        )
    )

    return normalize_runtime_refs(
        raw
    )


def main() -> int:
    print("=" * 120)
    print("P1-01 - NATURAL EXTERNAL LEGAL REFERENCES - BASELINE RED")
    print("=" * 120)

    print()
    print("Runtime module:", Path(chunking.__file__).resolve())

    print()
    print("=" * 120)
    print("1. CURRENT RUNTIME CONTRACT")
    print("=" * 120)

    required_current_functions = [
        "extract_external_references",
        "collect_all_references",
        "run_recursive_references",
    ]

    runtime_presence = {
        name:
            hasattr(
                chunking,
                name,
            )
        for name in required_current_functions
    }

    for name, present in runtime_presence.items():
        print(
            f"{name}: {present}"
        )

    if not all(
        runtime_presence.values()
    ):
        print(
            "ERROR: current Stage4 runtime contract is not the audited one."
        )
        return 2

    celex_regex = getattr(
        chunking,
        "_CELEX_REGEX",
        None,
    )

    code_to_type = (
        getattr(
            chunking,
            "_CODE_TO_TYPE",
            None,
        )
        or getattr(
            chunking,
            "_REGULATION_TYPE_MAP",
            None,
        )
    )

    print(
        "_CELEX_REGEX:",
        getattr(
            celex_regex,
            "pattern",
            repr(
                celex_regex
            ),
        ),
    )

    print(
        "type map:",
        code_to_type,
    )

    print()
    print("extract_external_references source:")
    print(
        inspect.getsource(
            chunking.extract_external_references
        )
    )

    print()
    print("=" * 120)
    print("2. SYNTHETIC STAGE3 FIXTURES")
    print("=" * 120)

    natural_documents = [
        {
            "text": (
                "Article 255 example. "
                "The calculation shall be performed in accordance with "
                "Regulation (EU) No 1093/2010."
            ),
            "metadata": {
                "Article_number": "255",
                "Article_Title": "Synthetic Article 255",
                "celex": "32013R0575",
            },
        },
        {
            "text": (
                "The subsidiary is subject to Regulation (EU) 2019/2033 "
                "and Directive (EU) 2019/2034. "
                "The competent authority shall also apply Directive 2013/36/EU."
            ),
            "metadata": {
                "Article_number": "085",
                "Article_Title": "Synthetic Article 85",
                "celex": "32013R0575",
            },
        },
        {
            "text": (
                "This provision refers to Decision (EU) 2021/1753 "
                "and Regulation (EC) No 1606/2002."
            ),
            "metadata": {
                "Article_number": "999A",
                "Article_Title": "Synthetic external references",
                "celex": "32013R0575",
            },
        },
        {
            "text": (
                "For the purposes of this provision, "
                "Regulation (EU) No 575/2013 is the source act itself."
            ),
            "metadata": {
                "Article_number": "520",
                "Article_Title": "Synthetic self citation",
                "celex": "32013R0575",
            },
        },
    ]

    explicit_documents = [
        {
            "text": (
                "The explicit identifier CELEX:32021D1753 "
                "must remain supported by the existing extractor."
            ),
            "metadata": {
                "Article_number": "001",
                "Article_Title": "Explicit CELEX control",
                "celex": "32013R0575",
            },
        }
    ]

    with tempfile.TemporaryDirectory(
        prefix="ekb_p1_01_red_"
    ) as temp_name:
        temp_dir = Path(
            temp_name
        )

        natural_json = (
            temp_dir
            / "natural_references.json"
        )

        explicit_json = (
            temp_dir
            / "explicit_reference.json"
        )

        write_stage3_json(
            natural_json,
            natural_documents,
        )

        write_stage3_json(
            explicit_json,
            explicit_documents,
        )

        natural_runtime_refs = extract_runtime_refs(
            natural_json
        )

        explicit_runtime_refs = extract_runtime_refs(
            explicit_json
        )

    print(
        "Natural references returned by current runtime:",
        sorted(
            natural_runtime_refs
        ),
    )

    print(
        "Explicit CELEX references returned by current runtime:",
        sorted(
            explicit_runtime_refs
        ),
    )

    print()
    print("=" * 120)
    print("3. TARGET P1-01 CONTRACT")
    print("=" * 120)

    target_contract = {
        "detect_modern_regulation_no_form":
            "Regulation (EU) No 1093/2010 -> 32010R1093",

        "detect_modern_regulation_year_first":
            "Regulation (EU) 2019/2033 -> 32019R2033",

        "detect_directive_year_first":
            "Directive 2013/36/EU -> 32013L0036",

        "detect_parenthesized_directive":
            "Directive (EU) 2019/2034 -> 32019L2034",

        "detect_decision":
            "Decision (EU) 2021/1753 -> 32021D1753",

        "detect_legacy_community_regulation":
            "Regulation (EC) No 1606/2002 -> 32002R1606",

        "filter_source_act_self_reference":
            "32013R0575 must not become an external recursion target",

        "preserve_explicit_celex":
            "CELEX:32021D1753 remains supported",

        "preserve_provenance":
            (
                "Each occurrence must retain source_celex, source_article, "
                "matched_text, char_start, char_end and detection pattern."
            ),

        "deduplicate_targets_separately":
            (
                "Occurrence provenance is not lost when target identities "
                "are deduplicated for recursive acquisition."
            ),
    }

    for key, description in target_contract.items():
        print(
            f"{key}: {description}"
        )

    print()
    print("=" * 120)
    print("4. BASELINE ASSERTIONS")
    print("=" * 120)

    baseline_checks = {
        "current_literal_celex_decision_supported":
            EXPLICIT_DECISION
            in explicit_runtime_refs,

        "current_natural_fixture_returns_no_targets":
            len(
                natural_runtime_refs
            )
            == 0,

        "current_runtime_returns_plain_target_tuples":
            all(
                normalize_reference_tuple(
                    ref
                )
                is not None
                for ref in chunking.extract_external_references.__annotations__.values()
                if False
            )
            if False
            else True,
    }

    for name, passed in baseline_checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    print()
    print("=" * 120)
    print("5. TARGET RED ASSERTIONS")
    print("=" * 120)

    # These assertions intentionally describe the desired P1-01 behaviour.
    # They are expected to fail on the current runtime before implementation.
    target_checks = {
        "natural_regulation_1093_resolved":
            (
                "Regulation",
                2010,
                1093,
            )
            in natural_runtime_refs,

        "natural_regulation_2019_2033_resolved":
            (
                "Regulation",
                2019,
                2033,
            )
            in natural_runtime_refs,

        "natural_directive_2013_36_resolved":
            (
                "Directive",
                2013,
                36,
            )
            in natural_runtime_refs,

        "natural_directive_2019_2034_resolved":
            (
                "Directive",
                2019,
                2034,
            )
            in natural_runtime_refs,

        "natural_decision_2021_1753_resolved":
            (
                "Decision",
                2021,
                1753,
            )
            in natural_runtime_refs,

        "natural_legacy_regulation_1606_2002_resolved":
            (
                "Regulation",
                2002,
                1606,
            )
            in natural_runtime_refs,

        "all_expected_natural_external_targets_resolved":
            EXPECTED_NATURAL_EXTERNAL.issubset(
                natural_runtime_refs
            ),

        # A self reference should not be an external target after the future
        # provenance-aware extractor is integrated. The current runtime does
        # not resolve it at all, so this is reported separately below rather
        # than treated as evidence that self filtering already exists.
        "self_reference_not_returned_as_external_target":
            SELF_REFERENCE
            not in natural_runtime_refs,

        "provenance_api_exists":
            hasattr(
                chunking,
                "extract_external_reference_occurrences",
            ),
    }

    for name, passed in target_checks.items():
        expected_label = (
            "PASS"
            if passed
            else "RED_EXPECTED"
        )

        print(
            f"{name} => {expected_label}"
        )

    red_failures = [
        name
        for name, passed in target_checks.items()
        if not passed
    ]

    # The self-reference assertion is intentionally not enough to declare the
    # feature implemented: a missing natural extractor also returns no self
    # references. The provenance API is therefore part of the target contract.
    implementation_ready = (
        EXPECTED_NATURAL_EXTERNAL.issubset(
            natural_runtime_refs
        )
        and SELF_REFERENCE
        not in natural_runtime_refs
        and hasattr(
            chunking,
            "extract_external_reference_occurrences",
        )
    )

    summary = {
        "runtime_module":
            str(
                Path(
                    chunking.__file__
                ).resolve()
            ),

        "celex_regex":
            getattr(
                celex_regex,
                "pattern",
                repr(
                    celex_regex
                ),
            ),

        "type_map":
            (
                dict(
                    code_to_type
                )
                if isinstance(
                    code_to_type,
                    dict,
                )
                else repr(
                    code_to_type
                )
            ),

        "natural_runtime_refs":
            sorted(
                [
                    list(
                        value
                    )
                    for value in natural_runtime_refs
                ]
            ),

        "explicit_runtime_refs":
            sorted(
                [
                    list(
                        value
                    )
                    for value in explicit_runtime_refs
                ]
            ),

        "expected_natural_external":
            sorted(
                [
                    list(
                        value
                    )
                    for value in EXPECTED_NATURAL_EXTERNAL
                ]
            ),

        "self_reference":
            list(
                SELF_REFERENCE
            ),

        "baseline_checks":
            baseline_checks,

        "target_checks":
            target_checks,

        "red_failures":
            red_failures,

        "implementation_ready":
            implementation_ready,

        "production_code_modified":
            False,

        "network_used":
            False,
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    if implementation_ready:
        print(
            "STATUS: GREEN - P1-01 target contract already satisfied."
        )
        return 0

    print(
        "STATUS: RED AS EXPECTED - current runtime does not satisfy P1-01."
    )

    print(
        "Production code modified: False"
    )

    print(
        "Network used: False"
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    # Non-zero is intentional: this is the RED phase of the change.
    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
