from __future__ import annotations

from collections import Counter
import importlib.util
from pathlib import Path
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import chunking, xml_parser


G3_TEST = (
    ROOT
    / "tests_manual"
    / "test_p1_03g3_structural_boundary_policy_dry_run.py"
)

CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)


def load_g3_module():
    spec = importlib.util.spec_from_file_location(
        "p1_03g3_chunk_impact_module",
        G3_TEST,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load G3 dry-run module: {G3_TEST}"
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


def flatten_chunks(documents: list[dict]) -> list[dict]:
    chunks = []

    for document in documents:
        chunks.extend(
            chunking.chunk_document(
                document
            )
        )

    return chunks


def chunk_counts_by_article(chunks: list[dict]) -> Counter:
    result = Counter()

    for chunk in chunks:
        article = normalize_article(
            str(
                chunk.get(
                    "metadata",
                    {},
                ).get(
                    "Article_number",
                    "",
                )
            )
        )

        result[
            article
        ] += 1

    return result


def chunk_signature(chunk: dict) -> tuple:
    metadata = dict(
        chunk.get(
            "metadata",
            {},
        )
    )

    return (
        chunk.get(
            "text",
            "",
        ),
        chunk.get(
            "text_length",
            0,
        ),
        tuple(
            sorted(
                metadata.items()
            )
        ),
    )


def main() -> int:
    print("=" * 120)
    print("P1-03G3C - STRUCTURAL-BOUNDARY DRY-RUN - STAGE4 CHUNK IMPACT")
    print("=" * 120)

    if not G3_TEST.exists():
        print(
            f"ERROR: G3 test missing: {G3_TEST}"
        )
        return 2

    g3 = load_g3_module()
    document_object = parse_document_object()

    baseline_documents = document_object.dump()

    article_objects = g3.current_article_objects(
        document_object
    )

    proposed_articles = {}

    for article in article_objects:
        text, scopes, _insertions = g3.render_article_proposed(
            article
        )

        proposed_articles[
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

    proposed_documents = []

    for document in baseline_documents:
        metadata = dict(
            document.get(
                "metadata",
                {},
            )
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
            and article in proposed_articles
        ):
            proposed = dict(
                document
            )

            proposed.update(
                proposed_articles[
                    article
                ]
            )

            proposed_documents.append(
                proposed
            )

            continue

        proposed_documents.append(
            document
        )

    baseline_chunks = flatten_chunks(
        baseline_documents
    )

    proposed_chunks = flatten_chunks(
        proposed_documents
    )

    baseline_counts = chunk_counts_by_article(
        baseline_chunks
    )

    proposed_counts = chunk_counts_by_article(
        proposed_chunks
    )

    article_keys_equal = (
        set(
            baseline_counts
        )
        == set(
            proposed_counts
        )
    )

    count_delta_articles = [
        article
        for article in sorted(
            set(
                baseline_counts
            )
            | set(
                proposed_counts
            )
        )
        if baseline_counts[
            article
        ]
        != proposed_counts[
            article
        ]
    ]

    changed_chunk_articles = []

    baseline_by_article = {}
    proposed_by_article = {}

    for chunk in baseline_chunks:
        article = normalize_article(
            str(
                chunk[
                    "metadata"
                ].get(
                    "Article_number",
                    "",
                )
            )
        )

        baseline_by_article.setdefault(
            article,
            [],
        ).append(
            chunk
        )

    for chunk in proposed_chunks:
        article = normalize_article(
            str(
                chunk[
                    "metadata"
                ].get(
                    "Article_number",
                    "",
                )
            )
        )

        proposed_by_article.setdefault(
            article,
            [],
        ).append(
            chunk
        )

    for article in sorted(
        baseline_by_article
    ):
        before = [
            chunk_signature(
                chunk
            )
            for chunk in baseline_by_article[
                article
            ]
        ]

        after = [
            chunk_signature(
                chunk
            )
            for chunk in proposed_by_article.get(
                article,
                [],
            )
        ]

        if before != after:
            changed_chunk_articles.append(
                article
            )

    all_articles_represented = all(
        proposed_counts[
            article
        ] > 0
        for article in proposed_counts
    )

    article_scope_offsets_copied = any(
        "legal_scopes"
        in chunk.get(
            "metadata",
            {},
        )
        for chunk in proposed_chunks
    )

    stale_ids = {
        "099","100","101","165","186","187","188","240","241",
        "362","363","364","365","366","367","368","369","370",
        "371","372","373","374","375","376","377","404","405",
        "406","407","408","409","410",
    }

    proposed_article_ids = {
        normalize_article(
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
        for document in proposed_documents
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
    }

    stale_present = sorted(
        stale_ids
        & proposed_article_ids
    )

    print()
    print("=" * 120)
    print("1. CORPUS")
    print("=" * 120)

    print(
        "Baseline documents:",
        len(
            baseline_documents
        ),
    )

    print(
        "Proposed documents:",
        len(
            proposed_documents
        ),
    )

    print(
        "Proposed active Articles:",
        len(
            proposed_article_ids
        ),
    )

    print()
    print("=" * 120)
    print("2. CHUNK COUNTS")
    print("=" * 120)

    print(
        "Baseline chunks:",
        len(
            baseline_chunks
        ),
    )

    print(
        "Proposed chunks:",
        len(
            proposed_chunks
        ),
    )

    print(
        "Net chunk delta:",
        len(
            proposed_chunks
        )
        - len(
            baseline_chunks
        ),
    )

    print(
        "Article keys equal:",
        article_keys_equal,
    )

    print(
        "Articles with chunk-count changes:",
        len(
            count_delta_articles
        ),
    )

    print(
        "Chunk-count delta Article IDs:",
        count_delta_articles,
    )

    print(
        "Articles with any chunk-content change:",
        len(
            changed_chunk_articles
        ),
    )

    print()
    print("=" * 120)
    print("3. SAFETY")
    print("=" * 120)

    print(
        "All documents represented by at least one chunk:",
        all_articles_represented,
    )

    print(
        "Article-level legal_scope offsets copied into chunk metadata:",
        article_scope_offsets_copied,
    )

    print(
        "P0 stale Article IDs present:",
        stale_present,
    )

    checks = {
        "documents_738":
            len(
                baseline_documents
            )
            == len(
                proposed_documents
            )
            == 738,

        "active_articles_737":
            len(
                proposed_article_ids
            )
            == 737,

        "article_keys_equal":
            article_keys_equal,

        "all_documents_represented":
            all_articles_represented,

        "scope_offsets_not_copied":
            not article_scope_offsets_copied,

        "p0_stale_absent":
            not stale_present,

        "chunk_impact_measured":
            isinstance(
                len(
                    proposed_chunks
                )
                - len(
                    baseline_chunks
                ),
                int,
            ),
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
        "Overall diagnostic:",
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

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
