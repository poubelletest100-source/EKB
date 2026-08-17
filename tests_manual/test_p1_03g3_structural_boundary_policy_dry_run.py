from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re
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


ALPHA_GLUE_RE = re.compile(
    r"\bArticle\s*(?P<number>\d+)(?P<letters>[A-Za-z]{3,})\b",
    re.IGNORECASE,
)

NUMERIC_COMMA_GLUE_RE = re.compile(
    r"\bArticle\s*(?P<number>\d{3,}),(?P<tail>\d+)\b",
    re.IGNORECASE,
)

ARTICLE_ZERO_RE = re.compile(
    r"^0$",
)

ARTICLE_ID_RE = re.compile(
    r"^(?P<number>\d+)(?P<suffix>[A-Z]*)$",
)


# Proposed P1-03G3 plain-text structural boundary policy.
#
# Deliberately *not* included:
# HT / IND / EXPONENT / EXPR / FRACTION / other inline formula tags.
# Those must remain concatenated because the characters jointly form one
# mathematical/token value.
TAG_SUFFIXES = {
    "term":
        " ",

    "dlist.item":
        "\n",

    "ti.art":
        "\n",

    "sti.art":
        "\n",

    "cell":
        "\t",

    "row":
        "\n",
}


@dataclass(frozen=True, slots=True)
class ProposedScope:
    char_start: int
    char_end: int
    scope_kind: str
    scope_level: str
    nested_article_ids: tuple[str, ...]


def normalize_article(
    value: str,
) -> str:
    text = str(
        value or ""
    ).strip().upper()

    match = ARTICLE_ID_RE.fullmatch(
        text
    )

    if match is None:
        return text

    return (
        str(
            int(
                match.group(
                    "number"
                )
            )
        )
        + match.group(
            "suffix"
        )
    )


def tag_suffix(
    tag_type: str,
) -> str:
    return TAG_SUFFIXES.get(
        str(
            tag_type or ""
        ).casefold(),
        "",
    )


def render_generic_proposed(
    tag,
) -> tuple[str, list[ProposedScope], Counter]:
    """Mirror GenericTag.__str__ with only the proposed structural suffixes."""
    if not tag.emits_output:
        return "", [], Counter()

    parts = []
    scopes = []
    insertions = Counter()
    current_length = 0

    def append(
        value: str,
    ) -> None:
        nonlocal current_length

        parts.append(
            value
        )

        current_length += len(
            value
        )

    if tag.tag_type == "quot.start":
        append(
            "‘"
        )

    if tag.tag_type == "quot.end":
        append(
            "’"
        )

    if tag.tag_type == "no.p":
        append(
            "\t"
            * tag.level
        )

    if tag.tag_type in {
        "item",
        "parag",
    }:
        append(
            "\n"
        )

    for child in tag.tab_tag:
        child_start = current_length

        if isinstance(
            child,
            xml_parser.GenericTag,
        ):
            (
                child_text,
                child_scopes,
                child_insertions,
            ) = render_generic_proposed(
                child
            )

            append(
                child_text
            )

            insertions.update(
                child_insertions
            )

            for scope in child_scopes:
                scopes.append(
                    ProposedScope(
                        char_start=(
                            child_start
                            + scope.char_start
                        ),
                        char_end=(
                            child_start
                            + scope.char_end
                        ),
                        scope_kind=scope.scope_kind,
                        scope_level=scope.scope_level,
                        nested_article_ids=scope.nested_article_ids,
                    )
                )

            continue

        append(
            str(
                child
            )
        )

    if tag.tag_type in {
        "parag",
        "p",
        "alinea",
    }:
        append(
            "\n"
        )

    if tag.tag_type in {
        "no.p",
        "no.parag",
    }:
        append(
            " "
        )

    suffix = tag_suffix(
        tag.tag_type
    )

    if suffix:
        append(
            suffix
        )

        insertions[
            str(
                tag.tag_type
            ).casefold()
        ] += 1

    rendered = "".join(
        parts
    )

    if (
        str(
            tag.tag_type
        ).casefold()
        == "quot.s"
        and getattr(
            tag,
            "source_tag",
            None,
        )
        is not None
    ):
        nested_ids = tuple(
            normalize_article(
                nested.attrs.get(
                    "identifier",
                    "",
                )
            )
            for nested in tag.source_tag.find_all(
                "article"
            )
            if str(
                nested.attrs.get(
                    "identifier",
                    "",
                )
            ).strip()
        )

        if nested_ids:
            scopes.append(
                ProposedScope(
                    char_start=0,
                    char_end=len(
                        rendered
                    ),
                    scope_kind="QUOT.S",
                    scope_level=str(
                        tag.source_tag.attrs.get(
                            "level",
                            "",
                        )
                    ),
                    nested_article_ids=nested_ids,
                )
            )

    return rendered, scopes, insertions


def article_heading(
    article,
) -> str:
    return article.dump_text(
        False,
        (
            "#",
            " ",
        ),
    )


def render_article_proposed(
    article,
) -> tuple[str, list[dict], Counter]:
    heading = article_heading(
        article
    )

    parts = [
        heading
    ]

    insertions = Counter()
    current_length = len(
        heading
    )
    raw_scopes = []

    for tag in article.tab_tag:
        if isinstance(
            tag,
            xml_parser.GenericTag,
        ):
            (
                rendered,
                scopes,
                local_insertions,
            ) = render_generic_proposed(
                tag
            )

            parts.append(
                rendered
            )

            insertions.update(
                local_insertions
            )

            for scope in scopes:
                raw_scopes.append(
                    {
                        "scope_kind":
                            scope.scope_kind,

                        "scope_level":
                            scope.scope_level,

                        "char_start":
                            current_length
                            + scope.char_start,

                        "char_end":
                            current_length
                            + scope.char_end,

                        "nested_article_ids":
                            list(
                                scope.nested_article_ids
                            ),
                    }
                )

            current_length += len(
                rendered
            )

            continue

        rendered = str(
            tag
        )

        parts.append(
            rendered
        )

        current_length += len(
            rendered
        )

    parts.append(
        "\n"
    )

    text = "".join(
        parts
    )

    current_scopes = (
        xml_parser._build_article_legal_scopes(
            article,
            str(
                article
            ),
        )
        if hasattr(
            xml_parser,
            "_build_article_legal_scopes",
        )
        else []
    )

    scopes_out = []

    for raw_scope in raw_scopes:
        matching = [
            scope
            for scope in current_scopes
            if (
                scope.get(
                    "scope_kind"
                )
                == raw_scope[
                    "scope_kind"
                ]
                and scope.get(
                    "nested_article_ids"
                )
                == raw_scope[
                    "nested_article_ids"
                ]
            )
        ]

        if len(
            matching
        ) != 1:
            raise RuntimeError(
                "Could not map proposed scope to current provenance for "
                f"Article {article.art_num}: {raw_scope!r}"
            )

        source_scope = matching[
            0
        ]

        scopes_out.append(
            {
                **raw_scope,

                "target_celex":
                    source_scope.get(
                        "target_celex",
                        "",
                    ),

                "resolution_status":
                    source_scope.get(
                        "resolution_status",
                        "UNRESOLVED",
                    ),

                "evidence_text":
                    source_scope.get(
                        "evidence_text",
                        "",
                    ),
            }
        )

    return text, scopes_out, insertions


def collect_article_objects(
    value,
) -> list:
    found = []

    if isinstance(
        value,
        xml_parser.Article,
    ):
        found.append(
            value
        )

        return found

    children = getattr(
        value,
        "tab_tag",
        None,
    )

    if children is None:
        return found

    for child in children:
        found.extend(
            collect_article_objects(
                child
            )
        )

    return found


def parse_document_object():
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
    )


def current_article_objects(
    document_object,
) -> list:
    found = []

    for top in document_object.tab_division:
        if isinstance(
            top,
            xml_parser.Article,
        ):
            found.append(
                top
            )
            continue

        if isinstance(
            top,
            xml_parser.Division,
        ):
            found.extend(
                collect_article_objects(
                    top
                )
            )

    return found


def raw_article_universe(
    article_objects: list,
) -> set[str]:
    # Active universe is sufficient for synthetic target safety metrics in this
    # G3 simulation. The raw 790-ID safety rule remains established by G1/G2.
    return {
        normalize_article(
            article.art_num
        )
        for article in article_objects
    }


def target_article_ids(
    occurrence,
) -> list[str]:
    return [
        normalize_article(
            target.article
        )
        for target in occurrence.targets
        if target.article
    ]


def count_lexical_defects(
    text: str,
) -> tuple[int, int]:
    return (
        len(
            list(
                ALPHA_GLUE_RE.finditer(
                    text
                )
            )
        ),
        len(
            list(
                NUMERIC_COMMA_GLUE_RE.finditer(
                    text
                )
            )
        ),
    )


def main() -> int:
    print("=" * 120)
    print("P1-03G3 - PROPOSED STRUCTURAL BOUNDARY POLICY - DRY-RUN")
    print("=" * 120)

    document_object = parse_document_object()

    articles = current_article_objects(
        document_object
    )

    article_ids = raw_article_universe(
        articles
    )

    changed_articles = []
    total_insertions = Counter()

    before_alpha = 0
    before_numeric = 0
    after_alpha = 0
    after_numeric = 0

    before_occurrence_count = 0
    after_occurrence_count = 0

    before_zero_targets = []
    after_zero_targets = []

    before_long_suffix_targets = []
    after_long_suffix_targets = []

    before_long_numeric_targets = []
    after_long_numeric_targets = []

    proposed_scope_rows = []

    known_bad_tokens_after = []

    for article in articles:
        source_article = normalize_article(
            article.art_num
        )

        before_text = str(
            article
        )

        (
            after_text,
            after_scopes,
            insertions,
        ) = render_article_proposed(
            article
        )

        total_insertions.update(
            insertions
        )

        if before_text != after_text:
            changed_articles.append(
                {
                    "article":
                        source_article,

                    "old_length":
                        len(
                            before_text
                        ),

                    "new_length":
                        len(
                            after_text
                        ),

                    "delta":
                        len(
                            after_text
                        )
                        - len(
                            before_text
                        ),

                    "insertions":
                        dict(
                            insertions
                        ),
                }
            )

        (
            old_alpha,
            old_numeric,
        ) = count_lexical_defects(
            before_text
        )

        (
            new_alpha,
            new_numeric,
        ) = count_lexical_defects(
            after_text
        )

        before_alpha += old_alpha
        before_numeric += old_numeric
        after_alpha += new_alpha
        after_numeric += new_numeric

        current_scopes = (
            xml_parser._build_article_legal_scopes(
                article,
                before_text,
            )
            if hasattr(
                xml_parser,
                "_build_article_legal_scopes",
            )
            else []
        )

        before_occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                before_text,
                source_celex="32013R0575",
                source_article=source_article,
                legal_scopes=current_scopes,
            )
        )

        after_occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                after_text,
                source_celex="32013R0575",
                source_article=source_article,
                legal_scopes=after_scopes,
            )
        )

        before_occurrence_count += len(
            before_occurrences
        )

        after_occurrence_count += len(
            after_occurrences
        )

        if after_scopes:
            proposed_scope_rows.append(
                {
                    "article":
                        source_article,

                    "scopes":
                        after_scopes,
                }
            )

        for phase, occurrences, zero_rows, suffix_rows, numeric_rows in (
            (
                "before",
                before_occurrences,
                before_zero_targets,
                before_long_suffix_targets,
                before_long_numeric_targets,
            ),
            (
                "after",
                after_occurrences,
                after_zero_targets,
                after_long_suffix_targets,
                after_long_numeric_targets,
            ),
        ):
            for occurrence in occurrences:
                for target_article in target_article_ids(
                    occurrence
                ):
                    if ARTICLE_ZERO_RE.fullmatch(
                        target_article
                    ):
                        zero_rows.append(
                            {
                                "article":
                                    source_article,

                                "matched_text":
                                    occurrence.matched_text,

                                "target_article":
                                    target_article,
                            }
                        )

                    match = ARTICLE_ID_RE.fullmatch(
                        target_article
                    )

                    if match is None:
                        continue

                    number = int(
                        match.group(
                            "number"
                        )
                    )

                    suffix = match.group(
                        "suffix"
                    )

                    if (
                        len(
                            suffix
                        )
                        >= 3
                        and target_article
                        not in article_ids
                    ):
                        suffix_rows.append(
                            {
                                "article":
                                    source_article,

                                "matched_text":
                                    occurrence.matched_text,

                                "target_article":
                                    target_article,
                            }
                        )

                    if (
                        number
                        >= 1000
                        and target_article
                        not in article_ids
                    ):
                        numeric_rows.append(
                            {
                                "article":
                                    source_article,

                                "matched_text":
                                    occurrence.matched_text,

                                "target_article":
                                    target_article,
                            }
                        )

        for token in (
            "255Dis",
            "256Ais",
            "256KSSFAKIRBea",
            "50aCalculation",
            "50bGeneral",
            "50cReporting",
            "50dCalculation",
        ):
            if token.casefold() in after_text.casefold():
                known_bad_tokens_after.append(
                    {
                        "article":
                            source_article,

                        "token":
                            token,
                    }
                )

    changed_ids = {
        row[
            "article"
        ]
        for row in changed_articles
    }

    expected_known_changed = {
        "259",
        "263",
        "325AH",
        "325AK",
        "383P",
        "383S",
        "384",
        "520",
    }

    print()
    print("=" * 120)
    print("1. DRY-RUN FOOTPRINT")
    print("=" * 120)

    print(
        "Active Article objects:",
        len(
            articles
        ),
    )

    print(
        "Articles whose text would change:",
        len(
            changed_articles
        ),
    )

    print(
        "Total inserted separator characters:",
        sum(
            row[
                "delta"
            ]
            for row in changed_articles
        ),
    )

    print(
        "Insertion counts by FORMEX tag:",
        dict(
            sorted(
                total_insertions.items()
            )
        ),
    )

    print(
        "Known G1/G2 Article IDs all affected:",
        expected_known_changed.issubset(
            changed_ids
        ),
    )

    print()
    print("Changed Article samples:")

    for row in changed_articles[
        :40
    ]:
        print(
            " ",
            row,
        )

    print()
    print("=" * 120)
    print("2. LEXICAL DEFECT TRANSITION")
    print("=" * 120)

    print(
        "Alphabetic glue before:",
        before_alpha,
    )

    print(
        "Alphabetic glue after:",
        after_alpha,
    )

    print(
        "Numeric/comma glue before:",
        before_numeric,
    )

    print(
        "Numeric/comma glue after:",
        after_numeric,
    )

    print(
        "Known malformed tokens remaining after:",
        known_bad_tokens_after,
    )

    print()
    print("=" * 120)
    print("3. LEGAL-ADDRESS SAFETY TRANSITION")
    print("=" * 120)

    print(
        "Occurrence count before:",
        before_occurrence_count,
    )

    print(
        "Occurrence count after:",
        after_occurrence_count,
    )

    print(
        "Article 0 targets before:",
        len(
            before_zero_targets
        ),
    )

    print(
        "Article 0 targets after:",
        len(
            after_zero_targets
        ),
    )

    print(
        ">=3-letter non-active targets before:",
        len(
            before_long_suffix_targets
        ),
    )

    print(
        ">=3-letter non-active targets after:",
        len(
            after_long_suffix_targets
        ),
    )

    print(
        ">=1000 non-active targets before:",
        len(
            before_long_numeric_targets
        ),
    )

    print(
        ">=1000 non-active targets after:",
        len(
            after_long_numeric_targets
        ),
    )

    print()
    print("=" * 120)
    print("4. QUOTED-SCOPE OFFSET DRY-RUN")
    print("=" * 120)

    print(
        "Scoped Articles:",
        len(
            proposed_scope_rows
        ),
    )

    for row in proposed_scope_rows:
        print(
            row
        )

    article_520_scope_ok = (
        len(
            proposed_scope_rows
        )
        == 1
        and proposed_scope_rows[
            0
        ][
            "article"
        ]
        == "520"
        and len(
            proposed_scope_rows[
                0
            ][
                "scopes"
            ]
        )
        == 1
        and proposed_scope_rows[
            0
        ][
            "scopes"
        ][
            0
        ][
            "target_celex"
        ]
        == "32012R0648"
        and proposed_scope_rows[
            0
        ][
            "scopes"
        ][
            0
        ][
            "nested_article_ids"
        ]
        == [
            "50A",
            "50B",
            "50C",
            "50D",
        ]
    )

    checks = {
        "active_articles_737":
            len(
                articles
            )
            == 737,

        "g1_alpha_before_8":
            before_alpha
            == 8,

        "g1_numeric_before_8":
            before_numeric
            == 8,

        "alpha_glue_after_0":
            after_alpha
            == 0,

        "numeric_comma_glue_after_0":
            after_numeric
            == 0,

        "known_malformed_tokens_after_0":
            not known_bad_tokens_after,

        "article_zero_before_4":
            len(
                before_zero_targets
            )
            == 4,

        "article_zero_after_0":
            not after_zero_targets,

        "long_suffix_after_0":
            not after_long_suffix_targets,

        "long_numeric_after_0":
            not after_long_numeric_targets,

        "occurrence_count_preserved":
            before_occurrence_count
            == after_occurrence_count,

        "all_known_g1_articles_changed":
            expected_known_changed.issubset(
                changed_ids
            ),

        "article_520_scope_semantics_preserved":
            article_520_scope_ok,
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
        "Overall dry-run:",
        "GREEN"
        if overall
        else "RED",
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

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
