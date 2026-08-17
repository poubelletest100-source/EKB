from __future__ import annotations

import inspect
from pathlib import Path
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()
    return text.lstrip("0") or "0"


def parse_article_520() -> dict:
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

    documents = xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    ).dump()

    return next(
        document
        for document in documents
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


def occurrence_signature(occurrence) -> tuple:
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


def main() -> int:
    print("=" * 120)
    print("P1-03E - LEGAL-ADDRESS CONSUMPTION OF STAGE3 LEGAL_SCOPES - CONTRACT RED")
    print("=" * 120)

    article = parse_article_520()

    text = str(
        article[
            "text"
        ]
    )

    scopes = article.get(
        "legal_scopes",
        [],
    )

    if len(scopes) != 1:
        print(
            f"ERROR: expected one Article 520 scope, found {len(scopes)}."
        )
        return 2

    scope = scopes[
        0
    ]

    scope_start = int(
        scope[
            "char_start"
        ]
    )

    scope_end = int(
        scope[
            "char_end"
        ]
    )

    print()
    print("=" * 120)
    print("1. STAGE3 SCOPE INPUT")
    print("=" * 120)

    print(
        "scope_kind:",
        scope[
            "scope_kind"
        ],
    )

    print(
        "scope_target_celex:",
        scope[
            "target_celex"
        ],
    )

    print(
        "scope_status:",
        scope[
            "resolution_status"
        ],
    )

    print(
        "scope_span:",
        (
            scope_start,
            scope_end,
        ),
    )

    print(
        "nested_article_ids:",
        scope[
            "nested_article_ids"
        ],
    )

    stage3_scope_ok = (
        scope[
            "scope_kind"
        ]
        == "QUOT.S"
        and scope[
            "target_celex"
        ]
        == "32012R0648"
        and scope[
            "resolution_status"
        ]
        == "RESOLVED"
        and scope[
            "nested_article_ids"
        ]
        == [
            "50A",
            "50B",
            "50C",
            "50D",
        ]
        and "Article 50a"
        in text[
            scope_start:
            scope_end
        ]
        and "Article 50d"
        in text[
            scope_start:
            scope_end
        ]
    )

    print(
        "Stage3 scope contract:",
        "PASS"
        if stage3_scope_ok
        else "FAIL",
    )

    if not stage3_scope_ok:
        return 2

    print()
    print("=" * 120)
    print("2. CURRENT LEGAL_ADDRESSES CAPABILITY")
    print("=" * 120)

    signature = inspect.signature(
        legal_addresses.extract_internal_reference_occurrences
    )

    has_legal_scopes_parameter = (
        "legal_scopes"
        in signature.parameters
    )

    occurrence_fields = {
        field_name
        for field_name in getattr(
            legal_addresses.InternalReferenceOccurrence,
            "__dataclass_fields__",
            {},
        )
    }

    has_effective_scope_celex = (
        "effective_scope_celex"
        in occurrence_fields
    )

    print(
        "extract_internal_reference_occurrences signature:",
        signature,
    )

    print(
        "legal_scopes parameter exists:",
        has_legal_scopes_parameter,
    )

    print(
        "InternalReferenceOccurrence.effective_scope_celex exists:",
        has_effective_scope_celex,
    )

    baseline_occurrences = (
        legal_addresses.extract_internal_reference_occurrences(
            text,
            source_celex="32013R0575",
            source_article="520",
        )
    )

    inside_scope = [
        occurrence
        for occurrence in baseline_occurrences
        if (
            scope_start
            <= occurrence.char_start
            and occurrence.char_end
            <= scope_end
        )
    ]

    outside_scope = [
        occurrence
        for occurrence in baseline_occurrences
        if not (
            scope_start
            <= occurrence.char_start
            and occurrence.char_end
            <= scope_end
        )
    ]

    inside_resolved = [
        occurrence
        for occurrence in inside_scope
        if occurrence.resolution_status
        == legal_addresses.RESOLVED
    ]

    nested_false_current = [
        occurrence
        for occurrence in inside_resolved
        if any(
            target.article
            in {
                "50A",
                "50B",
                "50C",
                "50D",
            }
            for target in occurrence.targets
        )
    ]

    article_520_false_current = [
        occurrence
        for occurrence in inside_resolved
        if any(
            target.article
            == "520"
            for target in occurrence.targets
        )
    ]

    print(
        "Baseline Article 520 occurrences:",
        len(
            baseline_occurrences
        ),
    )

    print(
        "Occurrences fully inside external QUOT.S:",
        len(
            inside_scope
        ),
    )

    print(
        "RESOLVED occurrences inside external QUOT.S:",
        len(
            inside_resolved
        ),
    )

    print(
        "RESOLVED nested 50A-50D targets inside QUOT.S:",
        len(
            nested_false_current
        ),
    )

    print(
        "RESOLVED Article 520 targets inside QUOT.S:",
        len(
            article_520_false_current
        ),
    )

    print()
    print("Nested false-current samples:")

    for occurrence in nested_false_current[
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
            },
        )

    print()
    print("False source-Article-520 samples:")

    for occurrence in article_520_false_current[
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
            },
        )

    print()
    print("=" * 120)
    print("3. TARGET CONTRACT")
    print("=" * 120)

    print(
        "New optional kw-only parameter: legal_scopes=None"
    )

    print(
        "Without legal_scopes, extraction must remain backward-compatible."
    )

    print(
        "With legal_scopes, a RESOLVED scope whose target CELEX differs from source_celex "
        "must prevent current-act RESOLVED edges inside that span."
    )

    print(
        "Scoped occurrences converted because of the host/quote boundary must expose "
        "effective_scope_celex='32012R0648'."
    )

    print(
        "Occurrences outside the quoted span must remain exactly unchanged."
    )

    if not has_legal_scopes_parameter:
        print()
        print("=" * 120)
        print("4. RESULT")
        print("=" * 120)

        print(
            "STATUS: RED AS EXPECTED - legal_addresses does not yet accept Stage3 legal_scopes."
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

    # -----------------------------------------------------------------------
    # Future GREEN assertions. These run only once production exposes the API.
    # -----------------------------------------------------------------------

    scoped_occurrences = (
        legal_addresses.extract_internal_reference_occurrences(
            text,
            source_celex="32013R0575",
            source_article="520",
            legal_scopes=scopes,
        )
    )

    scoped_inside = [
        occurrence
        for occurrence in scoped_occurrences
        if (
            scope_start
            <= occurrence.char_start
            and occurrence.char_end
            <= scope_end
        )
    ]

    scoped_outside = [
        occurrence
        for occurrence in scoped_occurrences
        if not (
            scope_start
            <= occurrence.char_start
            and occurrence.char_end
            <= scope_end
        )
    ]

    false_current_after = [
        occurrence
        for occurrence in scoped_inside
        if occurrence.resolution_status
        == legal_addresses.RESOLVED
    ]

    externalized = [
        occurrence
        for occurrence in scoped_inside
        if (
            occurrence.resolution_status
            == legal_addresses.EXTERNAL_ACT
            and getattr(
                occurrence,
                "effective_scope_celex",
                "",
            )
            == "32012R0648"
        )
    ]

    nested_occurrence_texts = {
        occurrence.matched_text
        for occurrence in externalized
        if any(
            token
            in occurrence.matched_text.casefold()
            for token in (
                "50a",
                "50c",
                "50d",
            )
        )
    }

    outside_before = [
        occurrence_signature(
            occurrence
        )
        for occurrence in outside_scope
    ]

    outside_after = [
        occurrence_signature(
            occurrence
        )
        for occurrence in scoped_outside
    ]

    backward_compatible = (
        [
            occurrence_signature(
                occurrence
            )
            for occurrence in (
                legal_addresses.extract_internal_reference_occurrences(
                    text,
                    source_celex="32013R0575",
                    source_article="520",
                )
            )
        ]
        == [
            occurrence_signature(
                occurrence
            )
            for occurrence in baseline_occurrences
        ]
    )

    checks = {
        "legal_scopes_parameter_exists":
            has_legal_scopes_parameter,

        "effective_scope_celex_field_exists":
            has_effective_scope_celex,

        "backward_compatible_without_legal_scopes":
            backward_compatible,

        "no_current_act_resolved_edges_inside_external_scope":
            not false_current_after,

        "externalized_scoped_occurrences_exist":
            bool(
                externalized
            ),

        "nested_50a_50c_50d_occurrences_externalized":
            any(
                "50a"
                in value.casefold()
                for value in nested_occurrence_texts
            )
            and any(
                "50c"
                in value.casefold()
                for value in nested_occurrence_texts
            )
            and any(
                "50d"
                in value.casefold()
                for value in nested_occurrence_texts
            ),

        "outside_scope_occurrences_exactly_unchanged":
            outside_before
            == outside_after,
    }

    print()
    print("=" * 120)
    print("4. FUNCTIONAL ASSERTIONS")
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

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
