from __future__ import annotations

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
    / "p1_03d_green_20260815"
    / "modules"
    / "legal_addresses.py"
)


def load_baseline_module():
    spec = importlib.util.spec_from_file_location(
        "legal_addresses_p1_03d_serialization_baseline",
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


def normalize_article(
    value: str,
) -> str:
    text = str(
        value or ""
    ).strip().upper()

    return text.lstrip(
        "0"
    ) or "0"


def extract_serialized(
    module,
    documents: list[dict],
) -> dict[str, list[dict]]:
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
            )
        )

        result[
            article
        ] = [
            occurrence.as_dict()
            for occurrence in occurrences
        ]

    return result


def main() -> int:
    print("=" * 120)
    print("P1-03E3 - OCCURRENCE SERIALIZATION BACKWARD-COMPATIBILITY")
    print("=" * 120)

    if not BASELINE_LEGAL_ADDRESSES.exists():
        print(
            f"ERROR: baseline missing: {BASELINE_LEGAL_ADDRESSES}"
        )
        return 2

    baseline = load_baseline_module()
    documents = parse_documents()

    article_documents = [
        document
        for document in documents
        if str(
            document.get(
                "metadata",
                {},
            ).get(
                "content_type",
                "article",
            )
        ).casefold()
        == "article"
    ]

    baseline_serialized = extract_serialized(
        baseline,
        documents,
    )

    current_serialized = extract_serialized(
        current_legal_addresses,
        documents,
    )

    mismatched_articles = [
        article
        for article in sorted(
            baseline_serialized
        )
        if baseline_serialized[
            article
        ]
        != current_serialized.get(
            article
        )
    ]

    baseline_total = sum(
        len(
            values
        )
        for values in baseline_serialized.values()
    )

    current_total = sum(
        len(
            values
        )
        for values in current_serialized.values()
    )

    first_difference = None

    for article in mismatched_articles:
        before_values = baseline_serialized[
            article
        ]

        after_values = current_serialized[
            article
        ]

        for index, (
            before,
            after,
        ) in enumerate(
            zip(
                before_values,
                after_values,
            )
        ):
            if before != after:
                first_difference = {
                    "article":
                        article,

                    "index":
                        index,

                    "baseline":
                        before,

                    "current":
                        after,

                    "baseline_keys":
                        sorted(
                            before.keys()
                        ),

                    "current_keys":
                        sorted(
                            after.keys()
                        ),
                }
                break

        if first_difference is not None:
            break

    print()
    print("=" * 120)
    print("1. LEGACY as_dict() COMPARISON")
    print("=" * 120)

    print(
        "Stage3 documents:",
        len(
            documents
        ),
    )

    print(
        "Stage3 Articles:",
        len(
            article_documents
        ),
    )

    print(
        "Baseline serialized occurrences:",
        baseline_total,
    )

    print(
        "Current serialized occurrences:",
        current_total,
    )

    print(
        "Articles with as_dict() differences:",
        len(
            mismatched_articles
        ),
    )

    if first_difference is not None:
        print(
            "First difference:",
            first_difference,
        )

    legacy_exact = (
        not mismatched_articles
    )

    print(
        "Legacy as_dict() byte-schema compatible:",
        legacy_exact,
    )

    print()
    print("=" * 120)
    print("2. SCOPED SERIALIZATION CONTRACT")
    print("=" * 120)

    article_520 = next(
        document
        for document in article_documents
        if normalize_article(
            str(
                document.get(
                    "metadata",
                    {},
                ).get(
                    "Article_number",
                    "",
                )
            )
        )
        == "520"
    )

    scoped_occurrences = (
        current_legal_addresses.extract_internal_reference_occurrences(
            str(
                article_520[
                    "text"
                ]
            ),
            source_celex="32013R0575",
            source_article="520",
            legal_scopes=article_520.get(
                "legal_scopes",
                [],
            ),
        )
    )

    scoped_with_effective_scope = [
        occurrence
        for occurrence in scoped_occurrences
        if occurrence.effective_scope_celex
    ]

    serialized_scoped = [
        occurrence.as_dict()
        for occurrence in scoped_with_effective_scope
    ]

    scoped_field_present = (
        bool(
            serialized_scoped
        )
        and all(
            item.get(
                "effective_scope_celex"
            )
            == "32012R0648"
            for item in serialized_scoped
        )
    )

    legacy_empty_scope_key_absent = all(
        "effective_scope_celex"
        not in item
        for values in current_serialized.values()
        for item in values
    )

    print(
        "Scoped occurrences with effective scope:",
        len(
            scoped_with_effective_scope
        ),
    )

    print(
        "Scoped as_dict() exposes non-empty effective_scope_celex:",
        scoped_field_present,
    )

    print(
        "Legacy as_dict() omits empty effective_scope_celex:",
        legacy_empty_scope_key_absent,
    )

    checks = {
        "stage3_documents_738":
            len(
                documents
            )
            == 738,

        "stage3_articles_737":
            len(
                article_documents
            )
            == 737,

        "legacy_occurrence_count_exact":
            baseline_total
            == current_total
            == 4739,

        "legacy_as_dict_exact":
            legacy_exact,

        "legacy_empty_effective_scope_key_absent":
            legacy_empty_scope_key_absent,

        "scoped_effective_scope_serialized":
            scoped_field_present,
    }

    print()
    print("=" * 120)
    print("3. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'RED_EXPECTED'}"
        )

    overall = all(
        checks.values()
    )

    print()
    print("=" * 120)
    print("4. RESULT")
    print("=" * 120)

    if overall:
        print(
            "Overall: GREEN"
        )
        return 0

    print(
        "Overall: RED - occurrence serialization is not fully backward-compatible."
    )

    print(
        "Production code modified by this test: False"
    )

    print(
        "Network used: False"
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
