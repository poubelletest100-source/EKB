from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.chunking as chunking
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
    / "p1_03_c5b_green_20260815"
    / "modules"
    / "xml_parser.py"
)


STALE_ARTICLE_IDS = {
    "099", "100", "101", "165", "186", "187", "188", "240", "241",
    "362", "363", "364", "365", "366", "367", "368", "369", "370",
    "371", "372", "373", "374", "375", "376", "377",
    "404", "405", "406", "407", "408", "409", "410",
}


def load_baseline_module():
    spec = importlib.util.spec_from_file_location(
        "xml_parser_p1_03_c5b_baseline",
        BASELINE_XML_PARSER,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load baseline module: {BASELINE_XML_PARSER}"
        )

    module = importlib.util.module_from_spec(
        spec
    )

    spec.loader.exec_module(
        module
    )

    return module


def parse_documents(module) -> list[dict]:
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
    ).dump()


def doc_key(document: dict) -> tuple[str, str]:
    metadata = document.get(
        "metadata",
        {},
    )

    return (
        str(
            metadata.get(
                "content_type",
                "article",
            )
        ),
        str(
            metadata.get(
                "Article_number",
                "",
            )
        ),
    )


def without_legal_scopes(document: dict) -> dict:
    return {
        key:
            value
        for key, value in document.items()
        if key != "legal_scopes"
    }


def main() -> int:
    print("=" * 120)
    print("P1-03D2 - QUOTED SCOPE PROVENANCE - STRICT NON-REGRESSION")
    print("=" * 120)

    if not BASELINE_XML_PARSER.exists():
        print(
            f"ERROR: baseline checkpoint missing: {BASELINE_XML_PARSER}"
        )
        return 2

    baseline_module = load_baseline_module()

    baseline_documents = parse_documents(
        baseline_module
    )

    current_documents = parse_documents(
        current_xml_parser
    )

    baseline_map = {
        doc_key(
            document
        ):
            document
        for document in baseline_documents
    }

    current_map = {
        doc_key(
            document
        ):
            document
        for document in current_documents
    }

    baseline_articles = [
        document
        for document in baseline_documents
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

    current_articles = [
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

    print()
    print("=" * 120)
    print("1. CORPUS COUNTS")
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
        "Baseline articles:",
        len(
            baseline_articles
        ),
    )

    print(
        "Current articles:",
        len(
            current_articles
        ),
    )

    keys_equal = (
        set(
            baseline_map
        )
        == set(
            current_map
        )
    )

    text_mismatches = []
    metadata_mismatches = []
    schema_mismatches = []

    if keys_equal:
        for key in sorted(
            baseline_map
        ):
            before = baseline_map[
                key
            ]

            after = current_map[
                key
            ]

            if before.get(
                "text"
            ) != after.get(
                "text"
            ):
                text_mismatches.append(
                    key
                )

            if before.get(
                "text_length"
            ) != after.get(
                "text_length"
            ):
                text_mismatches.append(
                    (
                        *key,
                        "text_length",
                    )
                )

            if before.get(
                "metadata"
            ) != after.get(
                "metadata"
            ):
                metadata_mismatches.append(
                    key
                )

            if (
                without_legal_scopes(
                    after
                )
                != before
            ):
                schema_mismatches.append(
                    key
                )

    print(
        "Document keys equal:",
        keys_equal,
    )

    print(
        "Text/text_length mismatches:",
        len(
            text_mismatches
        ),
    )

    print(
        "Metadata mismatches:",
        len(
            metadata_mismatches
        ),
    )

    print(
        "Unexpected schema/content mismatches:",
        len(
            schema_mismatches
        ),
    )

    print()
    print("=" * 120)
    print("2. LEGAL SCOPE CONTRACT")
    print("=" * 120)

    all_have_scope_list = all(
        isinstance(
            document.get(
                "legal_scopes"
            ),
            list,
        )
        for document in current_documents
    )

    scoped_documents = [
        document
        for document in current_documents
        if document.get(
            "legal_scopes"
        )
    ]

    total_scopes = sum(
        len(
            document.get(
                "legal_scopes",
                [],
            )
        )
        for document in current_documents
    )

    print(
        "All documents have legal_scopes list:",
        all_have_scope_list,
    )

    print(
        "Documents with at least one scope:",
        len(
            scoped_documents
        ),
    )

    print(
        "Total scopes:",
        total_scopes,
    )

    article_520 = next(
        (
            document
            for document in current_articles
            if str(
                document.get(
                    "metadata",
                    {},
                ).get(
                    "Article_number",
                    "",
                )
            ).lstrip(
                "0"
            ).upper()
            == "520"
        ),
        None,
    )

    article_520_scope_ok = False
    scope_span_roundtrip_ok = False

    if article_520 is not None:
        scopes = article_520.get(
            "legal_scopes",
            [],
        )

        if len(
            scopes
        ) == 1:
            scope = scopes[
                0
            ]

            start = scope.get(
                "char_start"
            )

            end = scope.get(
                "char_end"
            )

            text = article_520[
                "text"
            ]

            if (
                isinstance(
                    start,
                    int,
                )
                and isinstance(
                    end,
                    int,
                )
                and 0
                <= start
                < end
                <= len(
                    text
                )
            ):
                scoped_text = text[
                    start:end
                ]

                scope_span_roundtrip_ok = (
                    "Article 50a"
                    in scoped_text
                    and "Article 50d"
                    in scoped_text
                )

            article_520_scope_ok = (
                scope.get(
                    "scope_kind"
                )
                == "QUOT.S"
                and str(
                    scope.get(
                        "scope_level",
                        "",
                    )
                )
                == "1"
                and scope.get(
                    "target_celex"
                )
                == "32012R0648"
                and scope.get(
                    "resolution_status"
                )
                == "RESOLVED"
                and scope.get(
                    "nested_article_ids"
                )
                == [
                    "50A",
                    "50B",
                    "50C",
                    "50D",
                ]
                and "Regulation (EU) No 648/2012"
                in str(
                    scope.get(
                        "evidence_text",
                        "",
                    )
                )
            )

    print(
        "Article 520 scope contract:",
        article_520_scope_ok,
    )

    print(
        "Article 520 scope span roundtrip:",
        scope_span_roundtrip_ok,
    )

    print()
    print("=" * 120)
    print("3. P0 SELECTION NON-REGRESSION")
    print("=" * 120)

    current_article_ids = {
        str(
            document.get(
                "metadata",
                {},
            ).get(
                "Article_number",
                "",
            )
        )
        for document in current_articles
    }

    stale_present = sorted(
        STALE_ARTICLE_IDS
        & current_article_ids
    )

    print(
        "Stale P0 Article IDs present:",
        stale_present,
    )

    print()
    print("=" * 120)
    print("4. CHUNKING NON-REGRESSION")
    print("=" * 120)

    baseline_chunks = []
    current_chunks = []

    for document in baseline_documents:
        baseline_chunks.extend(
            chunking.chunk_document(
                document
            )
        )

    for document in current_documents:
        current_chunks.extend(
            chunking.chunk_document(
                document
            )
        )

    chunks_equal = (
        baseline_chunks
        == current_chunks
    )

    chunks_have_legal_scopes = any(
        "legal_scopes"
        in chunk
        for chunk in current_chunks
    )

    print(
        "Baseline chunks:",
        len(
            baseline_chunks
        ),
    )

    print(
        "Current chunks:",
        len(
            current_chunks
        ),
    )

    print(
        "Chunks byte-structure equal:",
        chunks_equal,
    )

    print(
        "Article-level scope offsets copied into chunks:",
        chunks_have_legal_scopes,
    )

    checks = {
        "documents_738":
            len(
                current_documents
            )
            == 738,

        "articles_737":
            len(
                current_articles
            )
            == 737,

        "document_identity_exact":
            keys_equal,

        "text_byte_exact":
            not text_mismatches,

        "metadata_exact":
            not metadata_mismatches,

        "only_new_top_level_field_is_legal_scopes":
            not schema_mismatches,

        "all_documents_have_legal_scopes":
            all_have_scope_list,

        "exactly_one_scoped_document":
            len(
                scoped_documents
            )
            == 1,

        "exactly_one_scope":
            total_scopes
            == 1,

        "article_520_scope_contract":
            article_520_scope_ok,

        "scope_span_roundtrip":
            scope_span_roundtrip_ok,

        "p0_stale_articles_absent":
            not stale_present,

        "chunks_3030":
            len(
                current_chunks
            )
            == 3030,

        "chunk_output_exactly_unchanged":
            chunks_equal,

        "article_offsets_not_blindly_copied_to_chunks":
            not chunks_have_legal_scopes,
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
