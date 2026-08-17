from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import importlib.util
from pathlib import Path
import re
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import chunking
import modules.legal_addresses as legal_addresses
import modules.xml_parser as current_xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

BASELINE_XML_PARSER = (
    ROOT
    / "checkpoints"
    / "p1_03f2_green_20260815"
    / "modules"
    / "xml_parser.py"
)


TAG_SUFFIXES = {
    "term": " ",
    "dlist.item": "\n",
    "ti.art": "\n",
    "sti.art": "\n",
    "cell": "\t",
    "row": "\n",
}


ALPHA_GLUE_RE = re.compile(
    r"\bArticle\s*(?P<number>\d+)(?P<letters>[A-Za-z]{3,})\b",
    re.IGNORECASE,
)

NUMERIC_COMMA_GLUE_RE = re.compile(
    r"\bArticle\s*(?P<number>\d{3,}),(?P<tail>\d+)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class ProposedScope:
    char_start: int
    char_end: int
    scope_kind: str
    scope_level: str
    nested_article_ids: tuple[str, ...]


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(
        name,
        path,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load module: {path}"
        )

    module = importlib.util.module_from_spec(
        spec
    )

    sys.modules[
        name
    ] = module

    spec.loader.exec_module(
        module
    )

    return module


def parse_with(module):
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

    return module.RegDocument(
        soup,
        source_file=CRR_XML.name,
    )


def normalize_article(value: str) -> str:
    text = str(
        value or ""
    ).strip().upper()

    match = re.fullmatch(
        r"(?P<number>\d+)(?P<suffix>[A-Z]*)",
        text,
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


def collect_article_objects(value, module) -> list:
    found = []

    if isinstance(
        value,
        module.Article,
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
                child,
                module,
            )
        )

    return found


def current_article_objects(document_object, module) -> list:
    found = []

    for top in document_object.tab_division:
        if isinstance(
            top,
            module.Article,
        ):
            found.append(
                top
            )
            continue

        if isinstance(
            top,
            module.Division,
        ):
            found.extend(
                collect_article_objects(
                    top,
                    module,
                )
            )

    return found


def tag_suffix(tag_type: str) -> str:
    return TAG_SUFFIXES.get(
        str(
            tag_type or ""
        ).casefold(),
        "",
    )


def render_generic_proposed(tag, module) -> tuple[str, list[ProposedScope]]:
    """Reproduce exactly the G3 validated Article-only separator policy."""
    if not tag.emits_output:
        return "", []

    parts = []
    scopes = []
    current_length = 0

    def append(value: str) -> None:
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
            module.GenericTag,
        ):
            child_text, child_scopes = render_generic_proposed(
                child,
                module,
            )

            append(
                child_text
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

    append(
        tag_suffix(
            tag.tag_type
        )
    )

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

    return rendered, scopes


def render_article_proposed(article, module) -> tuple[str, list[dict]]:
    heading = article.dump_text(
        False,
        (
            "#",
            " ",
        ),
    )

    parts = [
        heading
    ]

    current_length = len(
        heading
    )

    raw_scopes = []

    for tag in article.tab_tag:
        if isinstance(
            tag,
            module.GenericTag,
        ):
            rendered, scopes = render_generic_proposed(
                tag,
                module,
            )

            parts.append(
                rendered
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

    old_text = str(
        article
    )

    old_scopes = module._build_article_legal_scopes(
        article,
        old_text,
    )

    scopes_out = []

    for raw_scope in raw_scopes:
        matching = [
            scope
            for scope in old_scopes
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
                "Could not map proposed scope to baseline scope "
                f"for Article {article.art_num}: {raw_scope!r}"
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

    return text, scopes_out


def raw_article_ids() -> set[str]:
    parser = etree.XMLParser(
        recover=False,
        huge_tree=True,
        remove_blank_text=False,
    )

    tree = etree.parse(
        str(
            CRR_XML
        ),
        parser,
    )

    result = set()

    for node in tree.getroot().iter():
        if not isinstance(
            getattr(
                node,
                "tag",
                None,
            ),
            str,
        ):
            continue

        if etree.QName(
            node
        ).localname.upper() != "ARTICLE":
            continue

        identifier = ""

        for raw_name, value in node.attrib.items():
            try:
                name = etree.QName(
                    raw_name
                ).localname.upper()
            except ValueError:
                name = str(
                    raw_name
                ).upper()

            if name == "IDENTIFIER":
                identifier = str(
                    value
                )
                break

        if identifier:
            result.add(
                normalize_article(
                    identifier
                )
            )

    return result


def main() -> int:
    print("=" * 120)
    print("P1-03G4A - PRODUCTION STRUCTURAL-BOUNDARY TRANSITION - EXACT EQUIVALENCE")
    print("=" * 120)

    if not BASELINE_XML_PARSER.exists():
        print(
            f"ERROR: baseline checkpoint missing: {BASELINE_XML_PARSER}"
        )
        return 2

    baseline = load_module(
        BASELINE_XML_PARSER,
        "xml_parser_p1_03f2_g4_baseline",
    )

    baseline_object = parse_with(
        baseline
    )

    current_object = parse_with(
        current_xml_parser
    )

    baseline_documents = baseline_object.dump()
    current_documents = current_object.dump()

    baseline_articles = current_article_objects(
        baseline_object,
        baseline,
    )

    proposed_by_article = {}

    for article in baseline_articles:
        text, scopes = render_article_proposed(
            article,
            baseline,
        )

        proposed_by_article[
            normalize_article(
                article.art_num
            )
        ] = {
            "text":
                text,
            "text_length":
                len(
                    text
                ),
            "legal_scopes":
                scopes,
        }

    expected_documents = []

    for document in baseline_documents:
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

        content_type = str(
            metadata.get(
                "content_type",
                "article",
            )
        ).casefold()

        if (
            content_type == "article"
            and article in proposed_by_article
        ):
            proposed = dict(
                document
            )
            proposed.update(
                proposed_by_article[
                    article
                ]
            )
            expected_documents.append(
                proposed
            )
        else:
            expected_documents.append(
                document
            )

    exact_documents = (
        current_documents
        == expected_documents
    )

    metadata_mismatches = []
    text_mismatches = []
    scope_mismatches = []
    nonarticle_mismatches = []
    changed_articles = []
    text_delta = 0

    for before, expected, current in zip(
        baseline_documents,
        expected_documents,
        current_documents,
    ):
        metadata = current.get(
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

        content_type = str(
            metadata.get(
                "content_type",
                "article",
            )
        ).casefold()

        if (
            before.get(
                "metadata"
            )
            != current.get(
                "metadata"
            )
        ):
            metadata_mismatches.append(
                article
            )

        if (
            expected.get(
                "text"
            )
            != current.get(
                "text"
            )
            or expected.get(
                "text_length"
            )
            != current.get(
                "text_length"
            )
        ):
            text_mismatches.append(
                article
            )

        if (
            expected.get(
                "legal_scopes"
            )
            != current.get(
                "legal_scopes"
            )
        ):
            scope_mismatches.append(
                article
            )

        if content_type != "article":
            if before != current:
                nonarticle_mismatches.append(
                    article
                )
            continue

        if (
            before.get(
                "text"
            )
            != current.get(
                "text"
            )
        ):
            changed_articles.append(
                article
            )
            text_delta += (
                len(
                    current.get(
                        "text",
                        "",
                    )
                )
                - len(
                    before.get(
                        "text",
                        "",
                    )
                )
            )

    article_documents = [
        document
        for document in current_documents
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

    all_occurrences = []

    alpha_after = 0
    numeric_after = 0

    zero_targets = []
    long_suffix_targets = []
    long_numeric_targets = []

    raw_ids = raw_article_ids()

    for document in article_documents:
        metadata = document[
            "metadata"
        ]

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

        alpha_after += len(
            list(
                ALPHA_GLUE_RE.finditer(
                    text
                )
            )
        )

        numeric_after += len(
            list(
                NUMERIC_COMMA_GLUE_RE.finditer(
                    text
                )
            )
        )

        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex="32013R0575",
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        all_occurrences.extend(
            occurrences
        )

        for occurrence in occurrences:
            for target in occurrence.targets:
                if not target.article:
                    continue

                target_article = normalize_article(
                    target.article
                )

                if target_article == "0":
                    zero_targets.append(
                        (
                            article,
                            occurrence.as_dict(),
                        )
                    )

                match = re.fullmatch(
                    r"(?P<number>\d+)(?P<suffix>[A-Z]*)",
                    target_article,
                )

                if match is None:
                    continue

                if (
                    len(
                        match.group(
                            "suffix"
                        )
                    )
                    >= 3
                    and target_article
                    not in raw_ids
                ):
                    long_suffix_targets.append(
                        (
                            article,
                            occurrence.as_dict(),
                        )
                    )

                if (
                    int(
                        match.group(
                            "number"
                        )
                    )
                    >= 1000
                    and target_article
                    not in raw_ids
                ):
                    long_numeric_targets.append(
                        (
                            article,
                            occurrence.as_dict(),
                        )
                    )

    status_counts = Counter(
        occurrence.resolution_status
        for occurrence in all_occurrences
    )

    chunks = []

    for document in current_documents:
        chunks.extend(
            chunking.chunk_document(
                document
            )
        )

    active_ids = {
        normalize_article(
            str(
                document[
                    "metadata"
                ].get(
                    "Article_number",
                    "",
                )
            )
        )
        for document in article_documents
    }

    stale_ids = {
        "99","100","101","165","186","187","188","240","241",
        "362","363","364","365","366","367","368","369","370",
        "371","372","373","374","375","376","377","404","405",
        "406","407","408","409","410",
    }

    scoped_documents = [
        document
        for document in current_documents
        if document.get(
            "legal_scopes"
        )
    ]

    article_520 = next(
        document
        for document in article_documents
        if normalize_article(
            str(
                document[
                    "metadata"
                ].get(
                    "Article_number",
                    "",
                )
            )
        )
        == "520"
    )

    scope_520 = article_520[
        "legal_scopes"
    ][
        0
    ]

    span_520 = article_520[
        "text"
    ][
        scope_520[
            "char_start"
        ]:
        scope_520[
            "char_end"
        ]
    ]

    scope_520_ok = (
        len(
            article_520[
                "legal_scopes"
            ]
        )
        == 1
        and scope_520[
            "scope_kind"
        ]
        == "QUOT.S"
        and scope_520[
            "target_celex"
        ]
        == "32012R0648"
        and scope_520[
            "resolution_status"
        ]
        == "RESOLVED"
        and scope_520[
            "char_start"
        ]
        == 162
        and scope_520[
            "char_end"
        ]
        == 9938
        and scope_520[
            "nested_article_ids"
        ]
        == [
            "50A",
            "50B",
            "50C",
            "50D",
        ]
        and "Article 50a" in span_520
        and "Article 50d" in span_520
    )

    expected_suffixes = TAG_SUFFIXES

    current_suffixes = getattr(
        current_xml_parser.GenericTag,
        "STRUCTURAL_SUFFIXES",
        None,
    )

    print()
    print("=" * 120)
    print("1. EXACT PRODUCTION == VALIDATED DRY-RUN")
    print("=" * 120)

    print(
        "Baseline documents:",
        len(
            baseline_documents
        ),
    )

    print(
        "Current documents:",
        len(
            current_documents
        ),
    )

    print(
        "Expected documents:",
        len(
            expected_documents
        ),
    )

    print(
        "Exact full-document equality:",
        exact_documents,
    )

    print(
        "Metadata mismatches:",
        len(
            metadata_mismatches
        ),
    )

    print(
        "Text/text_length mismatches:",
        len(
            text_mismatches
        ),
    )

    print(
        "legal_scopes mismatches:",
        len(
            scope_mismatches
        ),
    )

    print(
        "Non-Article document mismatches:",
        len(
            nonarticle_mismatches
        ),
    )

    print()
    print("=" * 120)
    print("2. EXPECTED FOOTPRINT")
    print("=" * 120)

    print(
        "Active Articles:",
        len(
            article_documents
        ),
    )

    print(
        "Articles changed from P1-03F2 checkpoint:",
        len(
            changed_articles
        ),
    )

    print(
        "Total Article text-character delta:",
        text_delta,
    )

    print(
        "Structural suffix policy:",
        current_suffixes,
    )

    print()
    print("=" * 120)
    print("3. LEGAL-ADDRESS TRANSITION")
    print("=" * 120)

    print(
        "Occurrences:",
        len(
            all_occurrences
        ),
    )

    print(
        "Status counts:",
        dict(
            sorted(
                status_counts.items()
            )
        ),
    )

    print(
        "Alphabetic glue remaining:",
        alpha_after,
    )

    print(
        "Numeric/comma glue remaining:",
        numeric_after,
    )

    print(
        "Article 0 targets:",
        len(
            zero_targets
        ),
    )

    print(
        ">=3-letter non-raw targets:",
        len(
            long_suffix_targets
        ),
    )

    print(
        ">=1000 non-raw targets:",
        len(
            long_numeric_targets
        ),
    )

    print()
    print("=" * 120)
    print("4. SCOPE / CHUNK / P0")
    print("=" * 120)

    print(
        "Scoped documents:",
        len(
            scoped_documents
        ),
    )

    print(
        "Article 520 scope:",
        scope_520,
    )

    print(
        "Article 520 scope roundtrip/semantics:",
        scope_520_ok,
    )

    print(
        "Chunks:",
        len(
            chunks
        ),
    )

    print(
        "P0 stale IDs present:",
        sorted(
            active_ids
            & stale_ids
        ),
    )

    checks = {
        "documents_738":
            len(
                current_documents
            )
            == 738,

        "articles_737":
            len(
                article_documents
            )
            == 737,

        "production_exactly_matches_validated_dry_run":
            exact_documents,

        "metadata_exact":
            not metadata_mismatches,

        "text_exact":
            not text_mismatches,

        "scope_exact":
            not scope_mismatches,

        "nonarticle_documents_unchanged":
            not nonarticle_mismatches,

        "changed_articles_115":
            len(
                changed_articles
            )
            == 115,

        "article_text_delta_3993":
            text_delta
            == 3993,

        "structural_suffix_policy_exact":
            current_suffixes
            == expected_suffixes,

        "occurrences_4743":
            len(
                all_occurrences
            )
            == 4743,

        "status_distribution_exact":
            status_counts
            == Counter(
                {
                    legal_addresses.EXTERNAL_ACT:
                        476,
                    legal_addresses.RESOLVED:
                        4254,
                    legal_addresses.UNRESOLVED:
                        13,
                }
            ),

        "alpha_glue_0":
            alpha_after
            == 0,

        "numeric_comma_glue_0":
            numeric_after
            == 0,

        "article_zero_targets_0":
            not zero_targets,

        "long_suffix_nonraw_0":
            not long_suffix_targets,

        "long_numeric_nonraw_0":
            not long_numeric_targets,

        "one_scoped_document":
            len(
                scoped_documents
            )
            == 1,

        "article_520_scope_exact":
            scope_520_ok,

        "chunks_3012":
            len(
                chunks
            )
            == 3012,

        "p0_stale_absent":
            not (
                active_ids
                & stale_ids
            ),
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

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
