from __future__ import annotations

from collections import Counter
import importlib.util
from pathlib import Path
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as current_legal_addresses
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

BASELINE_LEGAL_ADDRESSES = (
    ROOT
    / "checkpoints"
    / "p1_03g_green_20260815"
    / "modules"
    / "legal_addresses.py"
)


def load_baseline_module():
    spec = importlib.util.spec_from_file_location(
        "legal_addresses_p1_03g_h4_baseline",
        BASELINE_LEGAL_ADDRESSES,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load baseline module: {BASELINE_LEGAL_ADDRESSES}"
        )

    module = importlib.util.module_from_spec(
        spec
    )

    sys.modules[
        spec.name
    ] = module

    spec.loader.exec_module(
        module
    )

    return module


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()
    return text.lstrip("0") or "0"


def parse_documents() -> list[dict]:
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

    return xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    ).dump()


def occurrence_dict(occurrence) -> dict:
    return occurrence.as_dict()


def extract_all(module, documents: list[dict]) -> dict[str, list[dict]]:
    result = {}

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

        occurrences = (
            module.extract_internal_reference_occurrences(
                str(
                    document.get(
                        "text",
                        "",
                    )
                ),
                source_celex="32013R0575",
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        result[
            article
        ] = [
            occurrence_dict(
                occurrence
            )
            for occurrence in occurrences
        ]

    return result


def main() -> int:
    print("=" * 120)
    print("P1-03H4B - STRICT ADDITIVE NON-REGRESSION VS P1-03G CHECKPOINT")
    print("=" * 120)

    if not BASELINE_LEGAL_ADDRESSES.exists():
        print(
            f"ERROR: baseline checkpoint missing: {BASELINE_LEGAL_ADDRESSES}"
        )
        return 2

    baseline_module = load_baseline_module()
    documents = parse_documents()

    baseline = extract_all(
        baseline_module,
        documents,
    )

    current = extract_all(
        current_legal_addresses,
        documents,
    )

    article_keys_equal = (
        set(
            baseline
        )
        == set(
            current
        )
    )

    baseline_total = sum(
        len(values)
        for values in baseline.values()
    )

    current_total = sum(
        len(values)
        for values in current.values()
    )

    baseline_removed_or_changed = []
    added_occurrences = []
    unexpected_added = []

    for article in sorted(
        baseline
    ):
        baseline_values = baseline[
            article
        ]

        current_values = current[
            article
        ]

        current_without_h = [
            item
            for item in current_values
            if item.get(
                "detection_pattern"
            )
            != "paragraph_implicit_current"
        ]

        if current_without_h != baseline_values:
            baseline_removed_or_changed.append(
                {
                    "article":
                        article,

                    "baseline_count":
                        len(
                            baseline_values
                        ),

                    "current_without_h_count":
                        len(
                            current_without_h
                        ),

                    "baseline":
                        baseline_values,

                    "current_without_h":
                        current_without_h,
                }
            )

        for item in current_values:
            if item.get(
                "detection_pattern"
            ) != "paragraph_implicit_current":
                continue

            added_occurrences.append(
                {
                    "article":
                        article,

                    **item,
                }
            )

            if (
                item.get(
                    "resolution_status"
                )
                != current_legal_addresses.RESOLVED
                or item.get(
                    "reference_kind"
                )
                != "PARAGRAPH"
                or not item.get(
                    "targets"
                )
            ):
                unexpected_added.append(
                    {
                        "article":
                            article,

                        **item,
                    }
                )

    added_status_counts = Counter(
        item[
            "resolution_status"
        ]
        for item in added_occurrences
    )

    source_target_mismatches = []

    for item in added_occurrences:
        source_article = normalize_article(
            item[
                "article"
            ]
        )

        for target in item[
            "targets"
        ]:
            target_article = normalize_article(
                str(
                    target.get(
                        "article",
                        "",
                    )
                )
            )

            if target_article != source_article:
                source_target_mismatches.append(
                    {
                        "source_article":
                            source_article,

                        "target":
                            target,

                        "occurrence":
                            item,
                    }
                )

    print()
    print("=" * 120)
    print("1. GLOBAL")
    print("=" * 120)

    print(
        "Article keys equal:",
        article_keys_equal,
    )

    print(
        "Baseline occurrences:",
        baseline_total,
    )

    print(
        "Current occurrences:",
        current_total,
    )

    print(
        "Net delta:",
        current_total
        - baseline_total,
    )

    print()
    print("=" * 120)
    print("2. STRICT BASELINE PRESERVATION")
    print("=" * 120)

    print(
        "Articles with baseline occurrence removed/changed/reordered:",
        len(
            baseline_removed_or_changed
        ),
    )

    if baseline_removed_or_changed:
        print(
            "Mismatch Article IDs:",
            [
                row[
                    "article"
                ]
                for row in baseline_removed_or_changed[
                    :30
                ]
            ],
        )

    print()
    print("=" * 120)
    print("3. ADDITIVE H OCCURRENCES")
    print("=" * 120)

    print(
        "Added paragraph_implicit_current occurrences:",
        len(
            added_occurrences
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

    print(
        "Unexpected added occurrence objects:",
        len(
            unexpected_added
        ),
    )

    print(
        "Added targets pointing outside source Article:",
        len(
            source_target_mismatches
        ),
    )

    if unexpected_added:
        print(
            "Unexpected added samples:",
            unexpected_added[
                :20
            ],
        )

    if source_target_mismatches:
        print(
            "Source-target mismatch samples:",
            source_target_mismatches[
                :20
            ],
        )

    checks = {
        "article_keys_equal":
            article_keys_equal,

        "baseline_total_4743":
            baseline_total
            == 4743,

        "current_total_4857":
            current_total
            == 4857,

        "net_delta_114":
            (
                current_total
                - baseline_total
            )
            == 114,

        "baseline_occurrences_exactly_preserved":
            not baseline_removed_or_changed,

        "exactly_114_additions":
            len(
                added_occurrences
            )
            == 114,

        "all_additions_resolved":
            added_status_counts
            == Counter(
                {
                    current_legal_addresses.RESOLVED:
                        114,
                }
            ),

        "all_additions_structurally_valid":
            not unexpected_added,

        "all_added_targets_same_source_article":
            not source_target_mismatches,
    }

    print()
    print("=" * 120)
    print("4. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)

    print(
        "Overall:",
        "GREEN"
        if overall
        else "RED",
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
