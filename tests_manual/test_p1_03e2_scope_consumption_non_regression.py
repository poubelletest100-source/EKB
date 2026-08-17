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
        "legal_addresses_p1_03d_baseline",
        BASELINE_LEGAL_ADDRESSES,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load baseline module: {BASELINE_LEGAL_ADDRESSES}"
        )

    module = importlib.util.module_from_spec(
        spec
    )

    # dataclasses may inspect sys.modules while creating classes.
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


def occurrence_signature(
    occurrence,
) -> tuple:
    # Deliberately excludes the new effective_scope_celex field so that legacy
    # behavioral equivalence can be compared with the P1-03D checkpoint.
    return (
        occurrence.source_celex,
        occurrence.source_article,
        occurrence.matched_text,
        occurrence.char_start,
        occurrence.char_end,
        occurrence.resolution_status,
        tuple(
            target.canonical_id
            for target in occurrence.targets
        ),
        occurrence.reference_kind,
        occurrence.detection_pattern,
        occurrence.external_act_text,
    )


def extract_all(
    module,
    documents: list[dict],
) -> dict[str, list[tuple]]:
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
            occurrence_signature(
                occurrence
            )
            for occurrence in occurrences
        ]

    return result


def inside(
    occurrence,
    start: int,
    end: int,
) -> bool:
    return (
        start
        <= occurrence.char_start
        and occurrence.char_end
        <= end
    )


def main() -> int:
    print("=" * 120)
    print("P1-03E2 - LEGAL SCOPE CONSUMPTION - STRICT NON-REGRESSION")
    print("=" * 120)

    if not BASELINE_LEGAL_ADDRESSES.exists():
        print(
            f"ERROR: baseline legal_addresses checkpoint missing: "
            f"{BASELINE_LEGAL_ADDRESSES}"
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

    print()
    print("=" * 120)
    print("1. LEGACY API NON-REGRESSION ACROSS ALL 737 ARTICLES")
    print("=" * 120)

    baseline_all = extract_all(
        baseline,
        documents,
    )

    current_all = extract_all(
        current_legal_addresses,
        documents,
    )

    article_keys_equal = (
        set(
            baseline_all
        )
        == set(
            current_all
        )
    )

    mismatched_articles = [
        article
        for article in sorted(
            baseline_all
        )
        if baseline_all[
            article
        ]
        != current_all.get(
            article
        )
    ]

    baseline_total = sum(
        len(
            values
        )
        for values in baseline_all.values()
    )

    current_total = sum(
        len(
            values
        )
        for values in current_all.values()
    )

    print(
        "Article keys equal:",
        article_keys_equal,
    )

    print(
        "Baseline occurrence total:",
        baseline_total,
    )

    print(
        "Current occurrence total without legal_scopes:",
        current_total,
    )

    print(
        "Articles with occurrence differences:",
        len(
            mismatched_articles
        ),
    )

    if mismatched_articles:
        print(
            "Mismatch examples:",
            mismatched_articles[
                :20
            ],
        )

    print()
    print("=" * 120)
    print("2. ARTICLE 520 FOREIGN QUOT.S")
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

    scopes = article_520.get(
        "legal_scopes",
        [],
    )

    if len(
        scopes
    ) != 1:
        print(
            f"ERROR: expected one Article 520 legal scope, found {len(scopes)}."
        )
        return 2

    scope = scopes[
        0
    ]

    start = int(
        scope[
            "char_start"
        ]
    )

    end = int(
        scope[
            "char_end"
        ]
    )

    text = str(
        article_520[
            "text"
        ]
    )

    before = (
        current_legal_addresses.extract_internal_reference_occurrences(
            text,
            source_celex="32013R0575",
            source_article="520",
        )
    )

    after = (
        current_legal_addresses.extract_internal_reference_occurrences(
            text,
            source_celex="32013R0575",
            source_article="520",
            legal_scopes=scopes,
        )
    )

    before_inside = [
        occurrence
        for occurrence in before
        if inside(
            occurrence,
            start,
            end,
        )
    ]

    after_inside = [
        occurrence
        for occurrence in after
        if inside(
            occurrence,
            start,
            end,
        )
    ]

    before_outside = [
        occurrence
        for occurrence in before
        if not inside(
            occurrence,
            start,
            end,
        )
    ]

    after_outside = [
        occurrence
        for occurrence in after
        if not inside(
            occurrence,
            start,
            end,
        )
    ]

    resolved_before_inside = [
        occurrence
        for occurrence in before_inside
        if occurrence.resolution_status
        == current_legal_addresses.RESOLVED
    ]

    resolved_after_inside = [
        occurrence
        for occurrence in after_inside
        if occurrence.resolution_status
        == current_legal_addresses.RESOLVED
    ]

    externalized = [
        occurrence
        for occurrence in after_inside
        if (
            occurrence.resolution_status
            == current_legal_addresses.EXTERNAL_ACT
            and occurrence.effective_scope_celex
            == "32012R0648"
        )
    ]

    nested_after = [
        occurrence
        for occurrence in after_inside
        if any(
            token
            in occurrence.matched_text.casefold()
            for token in (
                "50a",
                "50c",
                "50d",
            )
        )
    ]

    relative_host_after = [
        occurrence
        for occurrence in after_inside
        if occurrence.matched_text.casefold()
        in {
            "this article",
            "paragraph 2 of this article",
            "point (a)",
            "point (b)",
            "point (c)",
            "point (h)",
            "point (i)",
            "point (ii)",
        }
    ]

    outside_exact = (
        [
            occurrence_signature(
                occurrence
            )
            for occurrence in before_outside
        ]
        == [
            occurrence_signature(
                occurrence
            )
            for occurrence in after_outside
        ]
    )

    order_and_span_exact = (
        [
            (
                occurrence.matched_text,
                occurrence.char_start,
                occurrence.char_end,
            )
            for occurrence in before
        ]
        == [
            (
                occurrence.matched_text,
                occurrence.char_start,
                occurrence.char_end,
            )
            for occurrence in after
        ]
    )

    print(
        "Scope:",
        {
            "target_celex":
                scope[
                    "target_celex"
                ],
            "char_start":
                start,
            "char_end":
                end,
        },
    )

    print(
        "Occurrences before:",
        len(
            before
        ),
    )

    print(
        "Occurrences after:",
        len(
            after
        ),
    )

    print(
        "Occurrences inside scope:",
        len(
            before_inside
        ),
    )

    print(
        "RESOLVED inside before:",
        len(
            resolved_before_inside
        ),
    )

    print(
        "RESOLVED inside after:",
        len(
            resolved_after_inside
        ),
    )

    print(
        "Occurrences carrying effective_scope_celex=32012R0648:",
        len(
            externalized
        ),
    )

    print(
        "Outside-scope occurrences exactly unchanged:",
        outside_exact,
    )

    print(
        "Occurrence order/spans exactly unchanged:",
        order_and_span_exact,
    )

    print()
    print("Nested Article samples after scope application:")

    for occurrence in nested_after[
        :20
    ]:
        print(
            " ",
            {
                "matched_text":
                    occurrence.matched_text,

                "status":
                    occurrence.resolution_status,

                "targets":
                    [
                        target.canonical_id
                        for target in occurrence.targets
                    ],

                "effective_scope_celex":
                    occurrence.effective_scope_celex,
            },
        )

    print()
    print("Relative current-Article samples after scope application:")

    for occurrence in relative_host_after[
        :20
    ]:
        print(
            " ",
            {
                "matched_text":
                    occurrence.matched_text,

                "status":
                    occurrence.resolution_status,

                "targets":
                    [
                        target.canonical_id
                        for target in occurrence.targets
                    ],

                "effective_scope_celex":
                    occurrence.effective_scope_celex,
            },
        )

    print()
    print("=" * 120)
    print("3. SAME-ACT SCOPE SAFETY")
    print("=" * 120)

    synthetic_text = (
        "Article 92 and this Article."
    )

    synthetic_scope = [
        {
            "scope_kind":
                "QUOT.S",

            "scope_level":
                "1",

            "target_celex":
                "02013R0575-20260626",

            "resolution_status":
                "RESOLVED",

            "char_start":
                0,

            "char_end":
                len(
                    synthetic_text
                ),
        }
    ]

    synthetic_before = (
        current_legal_addresses.extract_internal_reference_occurrences(
            synthetic_text,
            source_celex="32013R0575",
            source_article="100",
        )
    )

    synthetic_after = (
        current_legal_addresses.extract_internal_reference_occurrences(
            synthetic_text,
            source_celex="32013R0575",
            source_article="100",
            legal_scopes=synthetic_scope,
        )
    )

    same_act_behavior_unchanged = (
        [
            occurrence_signature(
                occurrence
            )
            for occurrence in synthetic_before
        ]
        == [
            occurrence_signature(
                occurrence
            )
            for occurrence in synthetic_after
        ]
    )

    same_act_effective_scope_set = all(
        occurrence.effective_scope_celex
        == "32013R0575"
        for occurrence in synthetic_after
    )

    print(
        "Same-act statuses/targets unchanged:",
        same_act_behavior_unchanged,
    )

    print(
        "Same-act effective scope canonicalized:",
        same_act_effective_scope_set,
    )

    print()
    print("=" * 120)
    print("4. FAIL-CLOSED SCOPE VALIDATION")
    print("=" * 120)

    invalid_span_rejected = False

    try:
        current_legal_addresses.extract_internal_reference_occurrences(
            "Article 92.",
            source_celex="32013R0575",
            source_article="100",
            legal_scopes=[
                {
                    "scope_kind":
                        "QUOT.S",

                    "target_celex":
                        "32012R0648",

                    "resolution_status":
                        "RESOLVED",

                    "char_start":
                        0,

                    "char_end":
                        9999,
                }
            ],
        )
    except current_legal_addresses.LegalScopeValidationError:
        invalid_span_rejected = True

    print(
        "Invalid scope span rejected:",
        invalid_span_rejected,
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

        "legacy_article_keys_exact":
            article_keys_equal,

        "legacy_occurrence_total_exact":
            baseline_total
            == current_total,

        "legacy_occurrences_exact_all_articles":
            not mismatched_articles,

        "article_520_occurrence_count_preserved":
            len(
                before
            )
            == len(
                after
            )
            == 45,

        "article_520_inside_scope_count_preserved":
            len(
                before_inside
            )
            == len(
                after_inside
            )
            == 36,

        "article_520_resolved_before_27":
            len(
                resolved_before_inside
            )
            == 27,

        "article_520_resolved_after_0":
            len(
                resolved_after_inside
            )
            == 0,

        "article_520_all_inside_have_effective_emir_scope":
            all(
                occurrence.effective_scope_celex
                == "32012R0648"
                for occurrence in after_inside
            ),

        "outside_scope_exact":
            outside_exact,

        "order_and_spans_exact":
            order_and_span_exact,

        "nested_references_no_longer_host_resolved":
            all(
                occurrence.resolution_status
                != current_legal_addresses.RESOLVED
                and not occurrence.targets
                for occurrence in nested_after
            ),

        "relative_references_no_longer_host_resolved":
            all(
                occurrence.resolution_status
                != current_legal_addresses.RESOLVED
                and not occurrence.targets
                for occurrence in relative_host_after
            ),

        "same_act_scope_preserves_behavior":
            same_act_behavior_unchanged,

        "same_act_scope_canonicalized":
            same_act_effective_scope_set,

        "invalid_scope_span_fail_closed":
            invalid_span_rejected,
    }

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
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
    print("6. RESULT")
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

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
