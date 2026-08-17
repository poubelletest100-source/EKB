from __future__ import annotations

from collections import Counter, defaultdict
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

import modules.legal_addresses as legal_addresses
import modules.xml_parser as xml_parser


SOURCE_CELEX = "32013R0575"

CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

A2_TEST = (
    ROOT
    / "tests_manual"
    / "test_p1_03a2_internal_reference_oracle_diagnostic.py"
)

TARGET = (
    ROOT
    / "modules"
    / "legal_addresses.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c2b"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "strict_lexical_delta_reconciliation.json"
)

EXPECTED_POST_J5C2_SHA256 = (
    "c75e2b0c86d405dc04807e1c3e24432b7da426004bad3bbbd8837821c0275459"
)

EXPECTED_BASELINE = 4997
EXPECTED_RAW_STRICT = 1120


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()
    match = re.fullmatch(
        r"0*(\d+)([A-Z]*)",
        text,
    )
    if match is None:
        return text
    return str(int(match.group(1))) + match.group(2)


def load_a2():
    spec = importlib.util.spec_from_file_location(
        "p1_03a2_for_j5c2b",
        A2_TEST,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load A2 module.")

    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def parse_documents():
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

    for document in documents:
        metadata = document.get("metadata", {})

        if str(
            metadata.get(
                "content_type",
                "article",
            )
        ).casefold() != "article":
            continue

        article = normalize_article(
            metadata.get(
                "Article_number",
                "",
            )
        )

        articles[article] = document

    return documents, articles


def fingerprint(occurrence) -> tuple:
    return (
        str(occurrence.source_celex),
        str(occurrence.source_article),
        str(occurrence.matched_text),
        int(occurrence.char_start),
        int(occurrence.char_end),
        str(occurrence.resolution_status),
        tuple(
            str(
                getattr(
                    target,
                    "canonical_id",
                    "",
                )
            )
            for target in occurrence.targets
        ),
        str(occurrence.reference_kind),
        str(occurrence.detection_pattern),
        str(
            getattr(
                occurrence,
                "effective_scope_celex",
                "",
            )
            or ""
        ),
        str(
            getattr(
                occurrence,
                "external_target_celex",
                "",
            )
            or ""
        ),
    )


def occurrence_view(occurrence) -> dict:
    return {
        "source_article":
            str(occurrence.source_article),
        "matched_text":
            str(occurrence.matched_text),
        "span": [
            int(occurrence.char_start),
            int(occurrence.char_end),
        ],
        "status":
            str(occurrence.resolution_status),
        "reference_kind":
            str(occurrence.reference_kind),
        "detection_pattern":
            str(occurrence.detection_pattern),
        "targets": [
            str(
                getattr(
                    target,
                    "canonical_id",
                    "",
                )
            )
            for target in occurrence.targets
        ],
        "effective_scope_celex":
            str(
                getattr(
                    occurrence,
                    "effective_scope_celex",
                    "",
                )
                or ""
            ),
        "external_target_celex":
            str(
                getattr(
                    occurrence,
                    "external_target_celex",
                    "",
                )
                or ""
            ),
    }


def source_path_from_metadata(metadata: dict) -> str:
    # J5C2 does not consume source_path yet. For this delta diagnostic,
    # a stable non-empty placeholder is sufficient to enable contextual mode.
    # The real J5B context still provides canonical paths in its own run.
    levels = []

    for key, value in metadata.items():
        match = re.fullmatch(
            r"level\s+(\d+)",
            str(key).strip(),
            flags=re.IGNORECASE,
        )
        if match is None:
            continue

        levels.append(
            (
                int(match.group(1)),
                str(value or ""),
            )
        )

    levels.sort()

    return " | ".join(
        value
        for _, value in levels
    )


def main() -> int:
    current_hash = digest(TARGET)

    a2 = load_a2()

    historical_regex = getattr(
        a2,
        "STRICT_STRUCTURE_RE",
        None,
    )

    production_regex = getattr(
        legal_addresses,
        "_STRICT_STRUCTURE_RE",
        None,
    )

    if not isinstance(
        historical_regex,
        re.Pattern,
    ):
        raise RuntimeError(
            "Historical STRICT_STRUCTURE_RE missing."
        )

    if not isinstance(
        production_regex,
        re.Pattern,
    ):
        raise RuntimeError(
            "Production _STRICT_STRUCTURE_RE missing."
        )

    documents, articles = parse_documents()

    raw_historical = []
    raw_production = []
    direct_candidates = []

    baseline_by_article = {}
    contextual_by_article = {}

    for article, document in articles.items():
        text = str(
            document.get(
                "text",
                "",
            )
        )

        for match in historical_regex.finditer(text):
            raw_historical.append(
                (
                    article,
                    match.start(),
                    match.end(),
                    match.group(0),
                )
            )

        for match in production_regex.finditer(text):
            raw_production.append(
                (
                    article,
                    match.start(),
                    match.end(),
                    match.group(0),
                )
            )

        direct = list(
            legal_addresses._strict_structure_candidates(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
            )
        )

        direct_candidates.extend(
            (
                article,
                candidate.occurrence.char_start,
                candidate.occurrence.char_end,
                candidate.occurrence.matched_text,
                candidate.occurrence.reference_kind,
                candidate.occurrence.detection_pattern,
            )
            for candidate in direct
        )

        baseline_by_article[article] = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        contextual_by_article[article] = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
                structure_context={
                    "source_path":
                        source_path_from_metadata(
                            document.get(
                                "metadata",
                                {},
                            )
                        ),
                    "active_paths": (),
                },
            )
        )

    baseline_total = sum(
        len(rows)
        for rows in baseline_by_article.values()
    )

    contextual_total = sum(
        len(rows)
        for rows in contextual_by_article.values()
    )

    baseline_counter = Counter()
    contextual_counter = Counter()

    baseline_object_by_fp = {}
    contextual_object_by_fp = {}

    for article, rows in baseline_by_article.items():
        for occurrence in rows:
            fp = fingerprint(occurrence)
            baseline_counter[fp] += 1
            baseline_object_by_fp.setdefault(
                fp,
                occurrence,
            )

    for article, rows in contextual_by_article.items():
        for occurrence in rows:
            fp = fingerprint(occurrence)
            contextual_counter[fp] += 1
            contextual_object_by_fp.setdefault(
                fp,
                occurrence,
            )

    added_counter = (
        contextual_counter
        - baseline_counter
    )

    missing_counter = (
        baseline_counter
        - contextual_counter
    )

    added_rows = []

    for fp, count in added_counter.items():
        occurrence = contextual_object_by_fp[fp]

        for _ in range(count):
            added_rows.append(
                occurrence_view(
                    occurrence
                )
            )

    missing_rows = []

    for fp, count in missing_counter.items():
        occurrence = baseline_object_by_fp[fp]

        for _ in range(count):
            missing_rows.append(
                occurrence_view(
                    occurrence
                )
            )

    added_pattern_counts = Counter(
        row["detection_pattern"]
        for row in added_rows
    )

    added_kind_counts = Counter(
        row["reference_kind"]
        for row in added_rows
    )

    added_status_counts = Counter(
        row["status"]
        for row in added_rows
    )

    final_strict_rows = [
        occurrence_view(occurrence)
        for rows in contextual_by_article.values()
        for occurrence in rows
        if occurrence.detection_pattern
        == "strict_structure"
    ]

    final_strict_key_counts = Counter(
        (
            row["source_article"],
            row["span"][0],
            row["span"][1],
            row["matched_text"],
        )
        for row in final_strict_rows
    )

    raw_production_key_counts = Counter(
        raw_production
    )

    strict_final_not_raw = (
        final_strict_key_counts
        - raw_production_key_counts
    )

    raw_not_final_strict = (
        raw_production_key_counts
        - final_strict_key_counts
    )

    added_non_strict = [
        row
        for row in added_rows
        if row["detection_pattern"]
        != "strict_structure"
    ]

    duplicate_added_fingerprints = [
        {
            "fingerprint":
                list(fp),
            "added_count":
                count,
        }
        for fp, count in added_counter.items()
        if count > 1
    ]

    checks = {
        "post_j5c2_hash_matches":
            current_hash
            == EXPECTED_POST_J5C2_SHA256,

        "stage3_documents_738":
            len(documents) == 738,

        "stage3_articles_737":
            len(articles) == 737,

        "historical_regex_1120":
            len(raw_historical)
            == EXPECTED_RAW_STRICT,

        "production_regex_1120":
            len(raw_production)
            == EXPECTED_RAW_STRICT,

        "production_regex_exact_pattern":
            production_regex.pattern
            == historical_regex.pattern,

        "production_regex_exact_flags":
            production_regex.flags
            == historical_regex.flags,

        "direct_strict_candidates_1120":
            len(direct_candidates)
            == EXPECTED_RAW_STRICT,

        "baseline_4997":
            baseline_total
            == EXPECTED_BASELINE,

        "legacy_missing_0":
            not missing_rows,

        "network_not_used":
            True,
    }

    overall = all(checks.values())

    payload = {
        "phase": "P1-03J5C2B-V2",
        "purpose": (
            "Read-only reconciliation of the unexpected contextual total "
            "6121 after J5C2. Separates raw regex matches, direct strict "
            "candidates, final strict occurrences, and the exact fingerprint "
            "delta versus the 4997 no-context baseline."
        ),
        "hash": {
            "legal_addresses_sha256":
                current_hash,
        },
        "regex": {
            "historical_matches":
                len(raw_historical),
            "production_matches":
                len(raw_production),
            "pattern_equal":
                production_regex.pattern
                == historical_regex.pattern,
            "flags_equal":
                production_regex.flags
                == historical_regex.flags,
        },
        "direct": {
            "strict_candidates":
                len(direct_candidates),
        },
        "public_outputs": {
            "baseline_total":
                baseline_total,
            "contextual_total":
                contextual_total,
            "net_delta":
                contextual_total
                - baseline_total,
            "added_fingerprint_instances":
                len(added_rows),
            "missing_fingerprint_instances":
                len(missing_rows),
            "added_pattern_counts":
                dict(
                    sorted(
                        added_pattern_counts.items()
                    )
                ),
            "added_kind_counts":
                dict(
                    sorted(
                        added_kind_counts.items()
                    )
                ),
            "added_status_counts":
                dict(
                    sorted(
                        added_status_counts.items()
                    )
                ),
            "final_strict_occurrences":
                len(final_strict_rows),
            "strict_final_not_raw_count":
                sum(
                    strict_final_not_raw.values()
                ),
            "raw_not_final_strict_count":
                sum(
                    raw_not_final_strict.values()
                ),
            "added_non_strict_count":
                len(added_non_strict),
            "duplicate_added_fingerprints":
                duplicate_added_fingerprints,
        },
        "added_non_strict":
            added_non_strict,
        "added_rows_samples":
            added_rows[:80],
        "missing_rows":
            missing_rows,
        "strict_final_not_raw":
            [
                {
                    "key": list(key),
                    "count": count,
                }
                for key, count
                in strict_final_not_raw.items()
            ],
        "raw_not_final_strict":
            [
                {
                    "key": list(key),
                    "count": count,
                }
                for key, count
                in raw_not_final_strict.items()
            ],
        "checks": checks,
        "overall_diagnostic_green":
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
        ),
        encoding="utf-8",
    )

    print("=" * 120)
    print(
        "P1-03J5C2B V2 - STRICT LEXICAL DELTA RECONCILIATION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. REGEX / DIRECT CANDIDATE COUNTS")
    print("=" * 120)
    print(
        "legal_addresses.py SHA256:",
        current_hash,
    )
    print(
        "Historical regex matches:",
        len(raw_historical),
    )
    print(
        "Production regex matches:",
        len(raw_production),
    )
    print(
        "Pattern exact:",
        production_regex.pattern
        == historical_regex.pattern,
    )
    print(
        "Flags exact:",
        production_regex.flags
        == historical_regex.flags,
    )
    print(
        "Direct strict candidates:",
        len(direct_candidates),
    )

    print()
    print("=" * 120)
    print("2. PUBLIC OUTPUT DELTA")
    print("=" * 120)
    print(
        "Baseline total:",
        baseline_total,
    )
    print(
        "Contextual total:",
        contextual_total,
    )
    print(
        "Net delta:",
        contextual_total
        - baseline_total,
    )
    print(
        "Added fingerprint instances:",
        len(added_rows),
    )
    print(
        "Missing fingerprint instances:",
        len(missing_rows),
    )
    print(
        "Added pattern counts:",
        dict(
            sorted(
                added_pattern_counts.items()
            )
        ),
    )
    print(
        "Added kind counts:",
        dict(
            sorted(
                added_kind_counts.items()
            )
        ),
    )
    print(
        "Added status counts:",
        dict(
            sorted(
                added_status_counts.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("3. STRICT FINAL VS RAW")
    print("=" * 120)
    print(
        "Final strict occurrences:",
        len(final_strict_rows),
    )
    print(
        "Strict final not raw:",
        sum(
            strict_final_not_raw.values()
        ),
    )
    print(
        "Raw strict not final:",
        sum(
            raw_not_final_strict.values()
        ),
    )
    print(
        "Added non-strict occurrences:",
        len(added_non_strict),
    )

    print()
    print("=" * 120)
    print("4. ADDED NON-STRICT OCCURRENCES")
    print("=" * 120)

    for row in added_non_strict:
        print(row)

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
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
    print("6. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall diagnostic:",
        "GREEN"
        if overall
        else "RED",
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
    raise SystemExit(
        main()
    )
