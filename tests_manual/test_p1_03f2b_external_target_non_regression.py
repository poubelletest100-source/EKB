from __future__ import annotations

import importlib.util
from pathlib import Path
import re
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
    / "p1_03e_green_20260815"
    / "modules"
    / "legal_addresses.py"
)


ARTICLE_TOKEN = (
    r"\d+[A-Za-z]*"
    r"(?:\(\d+[A-Za-z]*\))?"
    r"(?:\([A-Za-z]+\))?"
    r"(?:\([ivxlcdmIVXLCDM]+\))?"
)

THAT_EXTERNAL_RE = re.compile(
    rf"""
    \b
    Articles?
    \s+
    {ARTICLE_TOKEN}
    (?:
        (?:
            \s*,\s*
            |
            \s+and\s+
            |
            \s+or\s+
            |
            \s+to\s+
        )
        {ARTICLE_TOKEN}
    )*
    \s+
    of
    \s+
    that
    \s+
    (?:Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

NESTED_THAT_EXTERNAL_RE = re.compile(
    rf"""
    \b
    (?:
        point
        \s+
        \([^)]+\)
        |
        paragraph
        \s+
        \(?\d+[A-Za-z]?\)?
    )
    \s+
    of
    \s+
    Article
    \s+
    {ARTICLE_TOKEN}
    \s+
    of
    \s+
    that
    \s+
    (?:Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

COORDINATED_EXTERNAL_RE = re.compile(
    r"""
    \b
    Article
    \s+
    \d+[A-Za-z]*(?:\([^)]+\))*
    \s+
    (?:and|or)
    \s+
    (?:
        point\s+\([^)]+\)\s+of\s+
    )?
    Article
    \s+
    \d+[A-Za-z]*(?:\([^)]+\))*
    \s*
    (?:
        ,
        [^.;]{0,100}?
    )?
    \s+
    of
    \s+
    (?:Regulation|Directive|Decision)
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)

THIS_REGULATION_RE = re.compile(
    rf"""
    \b
    Articles?
    \s+
    {ARTICLE_TOKEN}
    (?:
        (?:
            \s*,\s*
            |
            \s+and\s+
            |
            \s+or\s+
            |
            \s+to\s+
        )
        {ARTICLE_TOKEN}
    )*
    \s+
    of
    \s+
    this
    \s+
    Regulation
    \b
    """,
    re.IGNORECASE | re.VERBOSE,
)


def load_baseline_module():
    spec = importlib.util.spec_from_file_location(
        "legal_addresses_p1_03e_baseline",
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


def normalize_article(value: str) -> str:
    text = str(
        value or ""
    ).strip().upper()

    return text.lstrip(
        "0"
    ) or "0"


def identity_signature(occurrence) -> tuple:
    return (
        occurrence.source_celex,
        occurrence.source_article,
        occurrence.matched_text,
        occurrence.char_start,
        occurrence.char_end,
        occurrence.reference_kind,
        occurrence.detection_pattern,
        occurrence.external_act_text,
        getattr(
            occurrence,
            "effective_scope_celex",
            "",
        ),
    )


def target_signature(occurrence) -> tuple:
    return (
        occurrence.resolution_status,
        tuple(
            target.canonical_id
            for target in occurrence.targets
        ),
    )


def overlaps_span(
    occurrence,
    span: tuple[int, int],
) -> bool:
    start, end = span

    return not (
        occurrence.char_end
        <= start
        or end
        <= occurrence.char_start
    )


def phrase_spans(text: str) -> list[tuple[int, int, str]]:
    spans = []

    for regex, kind in (
        (
            THAT_EXTERNAL_RE,
            "THAT",
        ),
        (
            NESTED_THAT_EXTERNAL_RE,
            "THAT_NESTED",
        ),
        (
            COORDINATED_EXTERNAL_RE,
            "COORDINATED",
        ),
    ):
        for match in regex.finditer(
            text
        ):
            spans.append(
                (
                    match.start(),
                    match.end(),
                    kind,
                )
            )

    return spans


def main() -> int:
    print("=" * 120)
    print("P1-03F2B - EXTERNAL TARGET BINDING - STRICT NON-REGRESSION")
    print("=" * 120)

    if not BASELINE_LEGAL_ADDRESSES.exists():
        print(
            f"ERROR: baseline checkpoint missing: {BASELINE_LEGAL_ADDRESSES}"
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

    baseline_total = 0
    current_total = 0
    identity_mismatch_articles = []
    count_mismatch_articles = []
    outside_phrase_schema_mismatches = []
    changed_outside_phrase = []
    external_target_outside_phrase = []
    changed_occurrences = []
    targeted_occurrences = []
    empty_target_key_leaks = []
    serialized_target_mismatches = []

    this_regulation_candidates = 0
    this_regulation_failures = []

    article_520_after = None

    for document in article_documents:
        metadata = document.get(
            "metadata",
            {},
        )

        article = normalize_article(
            str(
                metadata.get(
                    "Article_number",
                    "",
                )
            )
        )

        text = str(
            document.get(
                "text",
                "",
            )
        )

        scopes = document.get(
            "legal_scopes",
            [],
        )

        before = baseline.extract_internal_reference_occurrences(
            text,
            source_celex="32013R0575",
            source_article=article,
            legal_scopes=scopes,
        )

        after = current_legal_addresses.extract_internal_reference_occurrences(
            text,
            source_celex="32013R0575",
            source_article=article,
            legal_scopes=scopes,
        )

        baseline_total += len(
            before
        )

        current_total += len(
            after
        )

        if len(
            before
        ) != len(
            after
        ):
            count_mismatch_articles.append(
                article
            )
            continue

        before_identity = [
            identity_signature(
                occurrence
            )
            for occurrence in before
        ]

        after_identity = [
            identity_signature(
                occurrence
            )
            for occurrence in after
        ]

        if before_identity != after_identity:
            identity_mismatch_articles.append(
                article
            )

        spans = [
            (
                start,
                end,
            )
            for start, end, _kind in phrase_spans(
                text
            )
        ]

        for index, (
            old,
            new,
        ) in enumerate(
            zip(
                before,
                after,
            )
        ):
            inside_target_phrase = any(
                overlaps_span(
                    new,
                    span,
                )
                for span in spans
            )

            behavior_changed = (
                target_signature(
                    old
                )
                != target_signature(
                    new
                )
            )

            external_target = getattr(
                new,
                "external_target_celex",
                "",
            )

            if behavior_changed or external_target:
                changed_occurrences.append(
                    (
                        article,
                        index,
                        old,
                        new,
                    )
                )

            if inside_target_phrase:
                targeted_occurrences.append(
                    (
                        article,
                        index,
                        old,
                        new,
                    )
                )

            if behavior_changed and not inside_target_phrase:
                changed_outside_phrase.append(
                    (
                        article,
                        index,
                        old.as_dict(),
                        new.as_dict(),
                    )
                )

            if external_target and not inside_target_phrase:
                external_target_outside_phrase.append(
                    (
                        article,
                        index,
                        new.as_dict(),
                    )
                )

            if not inside_target_phrase:
                if old.as_dict() != new.as_dict():
                    outside_phrase_schema_mismatches.append(
                        (
                            article,
                            index,
                            old.as_dict(),
                            new.as_dict(),
                        )
                    )

            serialized = new.as_dict()

            if external_target:
                if serialized.get(
                    "external_target_celex"
                ) != external_target:
                    serialized_target_mismatches.append(
                        (
                            article,
                            index,
                            serialized,
                        )
                    )
            else:
                if "external_target_celex" in serialized:
                    empty_target_key_leaks.append(
                        (
                            article,
                            index,
                            serialized,
                        )
                    )

        for match in THIS_REGULATION_RE.finditer(
            text
        ):
            this_regulation_candidates += 1

            overlaps = [
                occurrence
                for occurrence in after
                if overlaps_span(
                    occurrence,
                    (
                        match.start(),
                        match.end(),
                    ),
                )
            ]

            if (
                not any(
                    occurrence.resolution_status
                    == current_legal_addresses.RESOLVED
                    for occurrence in overlaps
                )
                or any(
                    getattr(
                        occurrence,
                        "external_target_celex",
                        "",
                    )
                    for occurrence in overlaps
                )
            ):
                this_regulation_failures.append(
                    {
                        "article":
                            article,

                        "matched_text":
                            match.group(
                                0
                            ),

                        "occurrences":
                            [
                                occurrence.as_dict()
                                for occurrence in overlaps
                            ],
                    }
                )

        if article == "520":
            article_520_after = after

    print()
    print("=" * 120)
    print("1. GLOBAL OCCURRENCE IDENTITY")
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
        "Baseline occurrences:",
        baseline_total,
    )

    print(
        "Current occurrences:",
        current_total,
    )

    print(
        "Articles with occurrence-count differences:",
        len(
            count_mismatch_articles
        ),
    )

    print(
        "Articles with identity/span/order differences:",
        len(
            identity_mismatch_articles
        ),
    )

    print(
        "Changed/targeted occurrence objects:",
        len(
            changed_occurrences
        ),
    )

    print(
        "Occurrence objects overlapping F2 phrase families:",
        len(
            targeted_occurrences
        ),
    )

    print()
    print("=" * 120)
    print("2. CHANGE LOCALIZATION")
    print("=" * 120)

    print(
        "Behavior changes outside F2 phrase spans:",
        len(
            changed_outside_phrase
        ),
    )

    print(
        "external_target_celex outside F2 phrase spans:",
        len(
            external_target_outside_phrase
        ),
    )

    print(
        "Serialized differences outside F2 phrase spans:",
        len(
            outside_phrase_schema_mismatches
        ),
    )

    print(
        "Empty external_target_celex keys leaked:",
        len(
            empty_target_key_leaks
        ),
    )

    print(
        "Non-empty serialization mismatches:",
        len(
            serialized_target_mismatches
        ),
    )

    print()
    print("=" * 120)
    print("3. P1-03E ARTICLE 520 NON-REGRESSION")
    print("=" * 120)

    if article_520_after is None:
        print(
            "ERROR: Article 520 not found."
        )
        return 2

    article_520_document = next(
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

    scope = article_520_document[
        "legal_scopes"
    ][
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

    inside_520_scope = [
        occurrence
        for occurrence in article_520_after
        if (
            scope_start
            <= occurrence.char_start
            and occurrence.char_end
            <= scope_end
        )
    ]

    resolved_inside_520 = [
        occurrence
        for occurrence in inside_520_scope
        if occurrence.resolution_status
        == current_legal_addresses.RESOLVED
    ]

    wrong_effective_scope = [
        occurrence
        for occurrence in inside_520_scope
        if occurrence.effective_scope_celex
        != "32012R0648"
    ]

    article_520_crr_targets = [
        occurrence
        for occurrence in inside_520_scope
        if getattr(
            occurrence,
            "external_target_celex",
            "",
        )
        == "32013R0575"
    ]

    print(
        "Occurrences inside EMIR scope:",
        len(
            inside_520_scope
        ),
    )

    print(
        "RESOLVED inside EMIR scope:",
        len(
            resolved_inside_520
        ),
    )

    print(
        "Wrong effective_scope_celex inside EMIR scope:",
        len(
            wrong_effective_scope
        ),
    )

    print(
        "Scoped occurrences explicitly targeting CRR:",
        len(
            article_520_crr_targets
        ),
    )

    print()
    print("=" * 120)
    print("4. 'OF THIS REGULATION' ANTI-REGRESSION")
    print("=" * 120)

    print(
        "Candidates:",
        this_regulation_candidates,
    )

    print(
        "Failures:",
        len(
            this_regulation_failures
        ),
    )

    print()
    print("=" * 120)
    print("5. SYNTHETIC FAIL-CLOSED CASE")
    print("=" * 120)

    unbound_text = (
        "The institution shall comply with Article 5 of that Regulation."
    )

    unbound = (
        current_legal_addresses.extract_internal_reference_occurrences(
            unbound_text,
            source_celex="32013R0575",
            source_article="100",
        )
    )

    unbound_overlaps = [
        occurrence
        for occurrence in unbound
        if "Article 5" in occurrence.matched_text
    ]

    unbound_fail_closed = (
        len(
            unbound_overlaps
        )
        == 1
        and unbound_overlaps[
            0
        ].resolution_status
        == current_legal_addresses.UNRESOLVED
        and not unbound_overlaps[
            0
        ].targets
        and not unbound_overlaps[
            0
        ].external_target_celex
    )

    this_text = (
        "The institution shall comply with Article 92 of this Regulation."
    )

    this_occurrences = (
        current_legal_addresses.extract_internal_reference_occurrences(
            this_text,
            source_celex="32013R0575",
            source_article="100",
        )
    )

    this_safe = (
        len(
            this_occurrences
        )
        == 1
        and this_occurrences[
            0
        ].resolution_status
        == current_legal_addresses.RESOLVED
        and this_occurrences[
            0
        ].targets[
            0
        ].article
        == "92"
        and not this_occurrences[
            0
        ].external_target_celex
    )

    print(
        "Unbound 'that Regulation' fails closed:",
        unbound_fail_closed,
    )

    print(
        "'this Regulation' remains internal:",
        this_safe,
    )

    checks = {
        "documents_738":
            len(
                documents
            )
            == 738,

        "articles_737":
            len(
                article_documents
            )
            == 737,

        "occurrence_count_4739_preserved":
            baseline_total
            == current_total
            == 4739,

        "occurrence_counts_per_article_preserved":
            not count_mismatch_articles,

        "identity_spans_order_preserved":
            not identity_mismatch_articles,

        "all_behavior_changes_localized_to_f2_phrases":
            not changed_outside_phrase,

        "external_target_only_on_f2_phrase_overlaps":
            not external_target_outside_phrase,

        "outside_phrase_serialization_exact":
            not outside_phrase_schema_mismatches,

        "empty_external_target_not_serialized":
            not empty_target_key_leaks,

        "nonempty_external_target_serialized_exact":
            not serialized_target_mismatches,

        "article_520_scope_count_36":
            len(
                inside_520_scope
            )
            == 36,

        "article_520_scope_still_zero_resolved":
            not resolved_inside_520,

        "article_520_effective_scope_preserved":
            not wrong_effective_scope,

        "article_520_has_crr_external_targets":
            bool(
                article_520_crr_targets
            ),

        "this_regulation_candidates_90":
            this_regulation_candidates
            == 90,

        "this_regulation_all_protected":
            not this_regulation_failures,

        "unbound_that_regulation_fail_closed":
            unbound_fail_closed,

        "synthetic_this_regulation_protected":
            this_safe,
    }

    print()
    print("=" * 120)
    print("6. ASSERTIONS")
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
    print("7. RESULT")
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
