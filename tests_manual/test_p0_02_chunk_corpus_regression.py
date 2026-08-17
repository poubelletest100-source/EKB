from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
import warnings


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.chunking as chunking
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUT_DIR = ROOT / "tests_manual" / "test_p0_02"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "chunk_corpus_summary.json"


EXPECTED_ARTICLE_COUNT = 737
EXPECTED_DOCUMENT_COUNT = 738
EXPECTED_CHUNK_COUNT = 3030

STALE_ARTICLES = {
    "099",
    "100",
    "101",
    "165",
    "186",
    "187",
    "188",
    "240",
    "241",
    "362",
    "363",
    "364",
    "365",
    "366",
    "367",
    "368",
    "369",
    "370",
    "371",
    "372",
    "373",
    "374",
    "375",
    "376",
    "377",
    "404",
    "405",
    "406",
    "407",
    "408",
    "409",
    "410",
}

FORBIDDEN_SIGNATURES = {
    "092A": [
        "Article 45d(4) or 45h(2)",
    ],
    "510": [
        "By 28 June 2025",
        "Article 428v",
    ],
}


def normalize_article_id(value: object) -> str:
    """Normalize article numbers without collapsing suffix-bearing identities."""
    raw = str(value or "").strip().upper()

    digits = ""
    suffix = ""

    for character in raw:
        if character.isdigit() and not suffix:
            digits += character
        elif character.isalpha():
            suffix += character

    if not digits:
        return raw

    return f"{int(digits):03d}{suffix}"


def parse_current_crr() -> List[Dict]:
    """Parse the frozen CRR with the current production xml_parser."""
    xml_text = CRR_XML.read_text(
        encoding="utf-8"
    )

    # The production parser intentionally uses BeautifulSoup(..., "lxml")
    # today. Reproduce that behavior exactly in this regression test.
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=XMLParsedAsHTMLWarning,
        )

        soup = BeautifulSoup(
            xml_text,
            "lxml",
        )

    document = xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    )

    return document.dump()


def build_chunks(
    documents: List[Dict],
) -> List[Dict]:
    """Run the current production chunker over every Stage3 document."""
    chunks: List[Dict] = []

    for document in documents:
        chunks.extend(
            chunking.chunk_document(
                document
            )
        )

    return chunks


def main() -> int:
    print("=" * 120)
    print("P0-02 - CURRENT PARSER -> CURRENT CHUNKER REGRESSION")
    print("=" * 120)

    if not CRR_XML.exists():
        print(
            f"ERROR: frozen CRR XML not found: {CRR_XML}"
        )
        return 2

    print()
    print("CRR XML :", CRR_XML)
    print("Parser  :", Path(xml_parser.__file__).resolve())
    print("Chunker :", Path(chunking.__file__).resolve())

    print()
    print("=" * 120)
    print("1. CURRENT STAGE3 DOCUMENTS")
    print("=" * 120)

    documents = parse_current_crr()

    article_documents: List[Dict] = []
    content_type_counts: Counter[str] = Counter()

    for document in documents:
        metadata = document.get(
            "metadata",
            {},
        )

        content_type = str(
            metadata.get(
                "content_type",
                "article",
            )
        ).casefold()

        content_type_counts[
            content_type
        ] += 1

        if content_type not in {
            "preamble",
            "annex",
        }:
            article_documents.append(
                document
            )

    article_ids = {
        normalize_article_id(
            document.get(
                "metadata",
                {},
            ).get(
                "Article_number",
                "",
            )
        )
        for document in article_documents
    }

    stale_stage3_ids = sorted(
        article_ids
        & STALE_ARTICLES
    )

    print(
        "Stage3 documents:",
        len(
            documents
        ),
    )

    print(
        "Article documents:",
        len(
            article_documents
        ),
    )

    print(
        "Content types:",
        dict(
            content_type_counts
        ),
    )

    print(
        "Stale article ids in Stage3:",
        stale_stage3_ids,
    )

    print()
    print("=" * 120)
    print("2. CURRENT STAGE4 CHUNKS")
    print("=" * 120)

    chunks = build_chunks(
        documents
    )

    chunks_by_article: Counter[str] = Counter()

    stale_chunk_ids = set()

    forbidden_hits = []

    for chunk in chunks:
        metadata = chunk.get(
            "metadata",
            {},
        )

        article_id = normalize_article_id(
            metadata.get(
                "Article_number",
                "",
            )
        )

        chunks_by_article[
            article_id
        ] += 1

        if article_id in STALE_ARTICLES:
            stale_chunk_ids.add(
                article_id
            )

        text = str(
            chunk.get(
                "text",
                "",
            )
        )

        for expected_article, signatures in FORBIDDEN_SIGNATURES.items():
            if article_id != expected_article:
                continue

            for signature in signatures:
                if signature in text:
                    forbidden_hits.append(
                        {
                            "article_id":
                                article_id,

                            "signature":
                                signature,

                            "chunk_index":
                                metadata.get(
                                    "chunk_index"
                                ),
                        }
                    )

    print(
        "Total chunks:",
        len(
            chunks
        ),
    )

    print(
        "Articles represented in chunks:",
        len(
            {
                article_id
                for article_id in chunks_by_article
                if article_id
                not in {
                    "PREAMBLE",
                    "",
                }
            }
        ),
    )

    print(
        "Stale article ids in chunks:",
        sorted(
            stale_chunk_ids
        ),
    )

    print(
        "Forbidden deleted signatures in chunks:",
        forbidden_hits,
    )

    print(
        "Article 092A chunks:",
        chunks_by_article.get(
            "092A",
            0,
        ),
    )

    print(
        "Article 510 chunks:",
        chunks_by_article.get(
            "510",
            0,
        ),
    )

    print()
    print("=" * 120)
    print("3. ASSERTIONS")
    print("=" * 120)

    checks = {
        "stage3_document_count_738":
            len(
                documents
            )
            == EXPECTED_DOCUMENT_COUNT,

        "stage3_article_count_737":
            len(
                article_documents
            )
            == EXPECTED_ARTICLE_COUNT,

        "stage3_no_stale_deleted_articles":
            not stale_stage3_ids,

        "chunk_count_3030":
            len(
                chunks
            )
            == EXPECTED_CHUNK_COUNT,

        "chunks_no_stale_deleted_articles":
            not stale_chunk_ids,

        "chunks_no_known_deleted_signatures":
            not forbidden_hits,

        "article_092A_is_chunked":
            chunks_by_article.get(
                "092A",
                0,
            )
            > 0,

        "article_510_is_chunked":
            chunks_by_article.get(
                "510",
                0,
            )
            > 0,
    }

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    summary = {
        "crr_xml":
            str(
                CRR_XML
            ),

        "parser":
            str(
                Path(
                    xml_parser.__file__
                ).resolve()
            ),

        "chunker":
            str(
                Path(
                    chunking.__file__
                ).resolve()
            ),

        "stage3_documents":
            len(
                documents
            ),

        "stage3_articles":
            len(
                article_documents
            ),

        "content_type_counts":
            dict(
                content_type_counts
            ),

        "stale_stage3_ids":
            stale_stage3_ids,

        "chunks":
            len(
                chunks
            ),

        "stale_chunk_ids":
            sorted(
                stale_chunk_ids
            ),

        "forbidden_hits":
            forbidden_hits,

        "article_092A_chunks":
            chunks_by_article.get(
                "092A",
                0,
            ),

        "article_510_chunks":
            chunks_by_article.get(
                "510",
                0,
            ),

        "checks":
            checks,

        "overall_green":
            overall,
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("4. RESULT")
    print("=" * 120)

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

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
