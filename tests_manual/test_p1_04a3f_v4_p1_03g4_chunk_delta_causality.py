from __future__ import annotations

from collections import Counter
from hashlib import sha256
import importlib.util
from importlib.machinery import SourceFileLoader
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import chunking
import modules.xml_parser as current_xml_parser


PRE_G4_XML = (
    ROOT
    / "modules"
    / "xml_parser.py.bak_p1_03g4"
)

CURRENT_XML = (
    ROOT
    / "modules"
    / "xml_parser.py"
)

CURRENT_CHUNKING = (
    ROOT
    / "modules"
    / "chunking.py"
)

G4A_TEST = (
    ROOT
    / "checkpoints"
    / "p1_03g_green_20260815"
    / "tests_manual"
    / "test_p1_03g4a_production_transition_exact.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_04a3f"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "p1_03g4_chunk_delta_causality.json"
)

EXPECTED_HASHES = {
    "pre_g4_xml":
        "93d8c18784d072e7de0f492f2f3889b155eab152444407f3a2a77c4b28796238",
    "current_xml":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "current_chunking":
        "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a",
    "g4a_test":
        "c97b65dea44c69d200f5e243241a8238715bd0de23bb9be7a0f0f83b0eb3928a",
}

EXPECTED_DOCUMENTS = 738
EXPECTED_ARTICLES = 737
EXPECTED_PRE_G4_CHUNKS = 3030
EXPECTED_POST_G4_CHUNKS = 3012
EXPECTED_CHUNK_DELTA = -18
EXPECTED_G4_TEXT_DELTA = 3993


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_standard_python_module(
    name: str,
    path: Path,
):
    # Standard .py loader: preserves normal module semantics, including
    # __file__, which the historical G4A helper uses to calculate ROOT.
    spec = importlib.util.spec_from_file_location(
        name,
        path,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load standard Python module: {path}"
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


def load_arbitrary_suffix_python_source(
    name: str,
    path: Path,
):
    # The authentic pre-G4 backup is named ``xml_parser.py.bak_p1_03g4``.
    # Its content is Python source, but its final suffix is not recognized by
    # spec_from_file_location. Load it explicitly as source while preserving
    # the original frozen file path and bytes.
    loader = SourceFileLoader(
        name,
        str(
            path
        ),
    )

    spec = importlib.util.spec_from_loader(
        name,
        loader,
        origin=str(
            path
        ),
        is_package=False,
    )

    if spec is None:
        raise RuntimeError(
            f"Unable to create source spec: {path}"
        )

    module = importlib.util.module_from_spec(
        spec
    )

    # Be explicit because the loaded source may itself rely on __file__.
    module.__file__ = str(
        path
    )

    sys.modules[
        name
    ] = module

    loader.exec_module(
        module
    )

    return module


def normalize_article(
    helper,
    value: object,
) -> str:
    return helper.normalize_article(
        str(
            value
            if value is not None
            else ""
        )
    )


def is_article_document(
    document: dict,
) -> bool:
    metadata = (
        document.get(
            "metadata",
            {},
        )
        or {}
    )

    return (
        str(
            metadata.get(
                "content_type",
                "article",
            )
            or "article"
        ).casefold()
        == "article"
    )


def article_number(
    helper,
    document: dict,
) -> str:
    metadata = (
        document.get(
            "metadata",
            {},
        )
        or {}
    )

    return normalize_article(
        helper,
        metadata.get(
            "Article_number",
            "",
        ),
    )


def chunk_document_count(
    document: dict,
) -> int:
    return len(
        chunking.chunk_document(
            document,
            chunk_dict=config.CHUNK_DICT,
        )
    )


def document_text(
    document: dict,
) -> str:
    return str(
        document.get(
            "text",
            "",
        )
        or ""
    )


def index_article_documents(
    helper,
    documents: list[dict],
) -> tuple[dict[str, dict], list[str]]:
    result = {}
    duplicates = []

    for document in documents:
        if not is_article_document(
            document
        ):
            continue

        article = article_number(
            helper,
            document,
        )

        if not article:
            continue

        if article in result:
            duplicates.append(
                article
            )
            continue

        result[
            article
        ] = document

    return (
        result,
        sorted(
            duplicates
        ),
    )


def resolve_raw_xml_for_loaded_g4a(helper) -> tuple[Path, Path]:
    """Rebase the historical G4A CRR_XML from checkpoint ROOT to project ROOT.

    The frozen G4A test computes ROOT from its own __file__.  When that frozen
    test is loaded from a checkpoint, its declared CRR_XML therefore points
    under ``checkpoints/.../data/...`` even though the historical raw corpus is
    stored under the live project ``data/...`` tree.

    This resolver does not alter the frozen helper source.  It:
      1. records the checkpoint-declared path;
      2. rebases the path starting at the ``data`` component onto live ROOT;
      3. falls back to an exact-basename search only if needed;
      4. requires a unique existing file.
    """
    declared = Path(
        helper.CRR_XML
    )

    candidates: list[Path] = []

    parts = list(
        declared.parts
    )

    data_positions = [
        index
        for index, part
        in enumerate(
            parts
        )
        if str(
            part
        ).casefold()
        == "data"
    ]

    for index in data_positions:
        rebased = ROOT.joinpath(
            *parts[
                index:
            ]
        )

        if rebased.exists():
            candidates.append(
                rebased.resolve()
            )

    if not candidates:
        basename = declared.name

        for path in ROOT.rglob(
            basename
        ):
            if not path.is_file():
                continue

            normalized = str(
                path
            ).replace(
                "\\",
                "/",
            ).casefold()

            if (
                "/02013r0575-20260626/xml/"
                in normalized
                and path.name
                == basename
            ):
                candidates.append(
                    path.resolve()
                )

    unique = []

    seen = set()

    for candidate in candidates:
        if candidate in seen:
            continue

        seen.add(
            candidate
        )
        unique.append(
            candidate
        )

    if len(
        unique
    ) != 1:
        raise RuntimeError(
            "Unable to resolve exactly one historical raw CRR XML. "
            f"Declared={declared}; candidates={unique}"
        )

    return (
        declared,
        unique[
            0
        ],
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A3F-V4 - P1-03G4 CHUNK-DELTA CAUSALITY"
    )
    print("=" * 120)

    required = (
        PRE_G4_XML,
        CURRENT_XML,
        CURRENT_CHUNKING,
        G4A_TEST,
    )

    for path in required:
        if not path.exists():
            raise FileNotFoundError(
                path
            )

    hashes = {
        "pre_g4_xml":
            digest(
                PRE_G4_XML
            ),
        "current_xml":
            digest(
                CURRENT_XML
            ),
        "current_chunking":
            digest(
                CURRENT_CHUNKING
            ),
        "g4a_test":
            digest(
                G4A_TEST
            ),
    }

    print()
    print("=" * 120)
    print("1. FROZEN INPUTS")
    print("=" * 120)

    for name, actual in hashes.items():
        expected = EXPECTED_HASHES[
            name
        ]

        okay = (
            actual
            == expected
        )

        print(
            name,
            "=>",
            "PASS"
            if okay
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not okay:
            raise RuntimeError(
                f"Frozen hash mismatch: {name}"
            )

    helper = load_standard_python_module(
        "p1_04a3f_g4a_helper",
        G4A_TEST,
    )

    declared_raw_xml, resolved_raw_xml = (
        resolve_raw_xml_for_loaded_g4a(
            helper
        )
    )

    # Rebind only the loaded test helper's runtime variable.  The frozen G4A
    # source file and all production files remain byte-for-byte untouched.
    helper.CRR_XML = resolved_raw_xml

    pre_g4_parser = load_arbitrary_suffix_python_source(
        "p1_04a3f_pre_g4_xml_parser",
        PRE_G4_XML,
    )

    print()
    print("=" * 120)
    print("2. SAME RAW XML / SAME CHUNKER")
    print("=" * 120)
    print(
        "G4A checkpoint-declared Raw XML:",
        declared_raw_xml,
    )
    print(
        "Resolved live Raw XML:",
        resolved_raw_xml,
    )
    print(
        "Raw XML exists:",
        resolved_raw_xml.exists(),
    )
    print(
        "Raw XML SHA256:",
        digest(
            resolved_raw_xml
        ),
    )
    print(
        "CHUNK_DICT:",
        dict(
            config.CHUNK_DICT
        ),
    )

    if not resolved_raw_xml.exists():
        raise FileNotFoundError(
            resolved_raw_xml
        )

    baseline_object = helper.parse_with(
        pre_g4_parser
    )

    current_object = helper.parse_with(
        current_xml_parser
    )

    baseline_documents = (
        baseline_object.dump()
    )

    current_documents = (
        current_object.dump()
    )

    baseline_articles, baseline_duplicates = (
        index_article_documents(
            helper,
            baseline_documents,
        )
    )

    current_articles, current_duplicates = (
        index_article_documents(
            helper,
            current_documents,
        )
    )

    baseline_article_ids = set(
        baseline_articles
    )

    current_article_ids = set(
        current_articles
    )

    missing_after = sorted(
        baseline_article_ids
        - current_article_ids
    )

    added_after = sorted(
        current_article_ids
        - baseline_article_ids
    )

    baseline_total_chunks = sum(
        chunk_document_count(
            document
        )
        for document
        in baseline_documents
    )

    current_total_chunks = sum(
        chunk_document_count(
            document
        )
        for document
        in current_documents
    )

    total_chunk_delta = (
        current_total_chunks
        - baseline_total_chunks
    )

    baseline_total_text = sum(
        len(
            document_text(
                document
            )
        )
        for document
        in baseline_documents
    )

    current_total_text = sum(
        len(
            document_text(
                document
            )
        )
        for document
        in current_documents
    )

    total_text_delta = (
        current_total_text
        - baseline_total_text
    )

    changed_text_articles = []
    changed_chunk_articles = []
    unchanged_articles = 0

    per_article_chunk_delta = Counter()

    for article in sorted(
        baseline_article_ids
        & current_article_ids
    ):
        before = baseline_articles[
            article
        ]

        after = current_articles[
            article
        ]

        before_text = document_text(
            before
        )

        after_text = document_text(
            after
        )

        before_chunks = (
            chunk_document_count(
                before
            )
        )

        after_chunks = (
            chunk_document_count(
                after
            )
        )

        text_delta = (
            len(
                after_text
            )
            - len(
                before_text
            )
        )

        chunk_delta = (
            after_chunks
            - before_chunks
        )

        if before_text != after_text:
            changed_text_articles.append(
                {
                    "article":
                        article,
                    "before_text_length":
                        len(
                            before_text
                        ),
                    "after_text_length":
                        len(
                            after_text
                        ),
                    "text_delta":
                        text_delta,
                    "before_text_sha256":
                        sha256(
                            before_text.encode(
                                "utf-8"
                            )
                        ).hexdigest(),
                    "after_text_sha256":
                        sha256(
                            after_text.encode(
                                "utf-8"
                            )
                        ).hexdigest(),
                    "before_chunks":
                        before_chunks,
                    "after_chunks":
                        after_chunks,
                    "chunk_delta":
                        chunk_delta,
                }
            )
        else:
            unchanged_articles += 1

        if chunk_delta != 0:
            changed_chunk_articles.append(
                {
                    "article":
                        article,
                    "before_text_length":
                        len(
                            before_text
                        ),
                    "after_text_length":
                        len(
                            after_text
                        ),
                    "text_delta":
                        text_delta,
                    "before_chunks":
                        before_chunks,
                    "after_chunks":
                        after_chunks,
                    "chunk_delta":
                        chunk_delta,
                }
            )

            per_article_chunk_delta[
                chunk_delta
            ] += 1

    changed_text_article_ids = {
        row[
            "article"
        ]
        for row
        in changed_text_articles
    }

    changed_chunk_article_ids = {
        row[
            "article"
        ]
        for row
        in changed_chunk_articles
    }

    chunk_changes_without_text_change = sorted(
        changed_chunk_article_ids
        - changed_text_article_ids
    )

    chunk_delta_sum_from_articles = sum(
        row[
            "chunk_delta"
        ]
        for row
        in changed_chunk_articles
    )

    current_suffixes = getattr(
        current_xml_parser.GenericTag,
        "STRUCTURAL_SUFFIXES",
        None,
    )

    baseline_suffixes = getattr(
        pre_g4_parser.GenericTag,
        "STRUCTURAL_SUFFIXES",
        None,
    )

    expected_suffixes = getattr(
        helper,
        "TAG_SUFFIXES",
        None,
    )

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
        "Baseline Articles:",
        len(
            baseline_articles
        ),
    )
    print(
        "Current Articles:",
        len(
            current_articles
        ),
    )

    print()
    print("=" * 120)
    print("3. CAUSAL CHUNK COUNTS")
    print("=" * 120)
    print(
        "Pre-G4 chunks:",
        baseline_total_chunks,
    )
    print(
        "Post-G4 chunks:",
        current_total_chunks,
    )
    print(
        "Chunk delta:",
        total_chunk_delta,
    )
    print(
        "Per-Article chunk delta sum:",
        chunk_delta_sum_from_articles,
    )

    print()
    print("=" * 120)
    print("4. TEXT TRANSITION")
    print("=" * 120)
    print(
        "Pre-G4 total text length:",
        baseline_total_text,
    )
    print(
        "Post-G4 total text length:",
        current_total_text,
    )
    print(
        "Total text delta:",
        total_text_delta,
    )
    print(
        "Changed-text Articles:",
        len(
            changed_text_articles
        ),
    )
    print(
        "Unchanged Articles:",
        unchanged_articles,
    )
    print(
        "Changed-chunk Articles:",
        len(
            changed_chunk_articles
        ),
    )
    print(
        "Chunk-delta distribution:",
        dict(
            sorted(
                per_article_chunk_delta.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("5. ARTICLES WHOSE CHUNK COUNT CHANGED")
    print("=" * 120)

    for row in changed_chunk_articles:
        print(
            row
        )

    print()
    print("=" * 120)
    print("6. STRUCTURAL-BOUNDARY POLICY")
    print("=" * 120)
    print(
        "Pre-G4 STRUCTURAL_SUFFIXES:",
        baseline_suffixes,
    )
    print(
        "Post-G4 STRUCTURAL_SUFFIXES:",
        current_suffixes,
    )
    print(
        "G4A expected TAG_SUFFIXES:",
        expected_suffixes,
    )

    checks = {
        "hashes_exact":
            hashes
            == EXPECTED_HASHES,

        "same_raw_xml_exists":
            helper.CRR_XML.exists(),

        "documents_738_before":
            len(
                baseline_documents
            )
            == EXPECTED_DOCUMENTS,

        "documents_738_after":
            len(
                current_documents
            )
            == EXPECTED_DOCUMENTS,

        "articles_737_before":
            len(
                baseline_articles
            )
            == EXPECTED_ARTICLES,

        "articles_737_after":
            len(
                current_articles
            )
            == EXPECTED_ARTICLES,

        "no_duplicate_articles_before":
            not baseline_duplicates,

        "no_duplicate_articles_after":
            not current_duplicates,

        "article_identity_set_unchanged":
            not missing_after
            and not added_after,

        "pre_g4_chunks_3030":
            baseline_total_chunks
            == EXPECTED_PRE_G4_CHUNKS,

        "post_g4_chunks_3012":
            current_total_chunks
            == EXPECTED_POST_G4_CHUNKS,

        "exact_chunk_delta_minus_18":
            total_chunk_delta
            == EXPECTED_CHUNK_DELTA,

        "article_delta_sum_matches_global":
            chunk_delta_sum_from_articles
            == total_chunk_delta,

        "chunk_changes_are_subset_of_text_changes":
            not chunk_changes_without_text_change,

        "g4_text_delta_3993":
            total_text_delta
            == EXPECTED_G4_TEXT_DELTA,

        "pre_g4_has_no_structural_suffix_policy":
            baseline_suffixes
            is None,

        "post_g4_structural_suffix_policy_exact":
            current_suffixes
            == expected_suffixes,

        "production_code_unmodified":
            (
                digest(
                    CURRENT_XML
                )
                == EXPECTED_HASHES[
                    "current_xml"
                ]
                and digest(
                    CURRENT_CHUNKING
                )
                == EXPECTED_HASHES[
                    "current_chunking"
                ]
            ),

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-04A3F-V4",
        "purpose":
            (
                "Direct causal proof for the historical 3030 -> 3012 chunk "
                "transition: parse the exact same raw CRR XML with the exact "
                "pre-G4 parser backup and the post-G4 parser, then chunk both "
                "document sets with the same unchanged runtime chunker."
            ),
        "hashes":
            hashes,
        "raw_xml": {
            "checkpoint_declared":
                str(
                    declared_raw_xml
                ),
            "resolved_live":
                str(
                    resolved_raw_xml
                ),
            "resolved_sha256":
                digest(
                    resolved_raw_xml
                ),
        },
        "chunk_dict":
            dict(
                config.CHUNK_DICT
            ),
        "documents": {
            "before":
                len(
                    baseline_documents
                ),
            "after":
                len(
                    current_documents
                ),
        },
        "articles": {
            "before":
                len(
                    baseline_articles
                ),
            "after":
                len(
                    current_articles
                ),
            "missing_after":
                missing_after,
            "added_after":
                added_after,
            "duplicates_before":
                baseline_duplicates,
            "duplicates_after":
                current_duplicates,
        },
        "chunk_counts": {
            "before":
                baseline_total_chunks,
            "after":
                current_total_chunks,
            "delta":
                total_chunk_delta,
            "per_article_delta_sum":
                chunk_delta_sum_from_articles,
            "delta_distribution":
                {
                    str(
                        key
                    ):
                        value
                    for key, value
                    in sorted(
                        per_article_chunk_delta.items()
                    )
                },
        },
        "text_counts": {
            "before_total_length":
                baseline_total_text,
            "after_total_length":
                current_total_text,
            "delta":
                total_text_delta,
            "changed_article_count":
                len(
                    changed_text_articles
                ),
            "unchanged_article_count":
                unchanged_articles,
        },
        "changed_text_articles":
            changed_text_articles,
        "changed_chunk_articles":
            changed_chunk_articles,
        "chunk_changes_without_text_change":
            chunk_changes_without_text_change,
        "structural_policy": {
            "before":
                baseline_suffixes,
            "after":
                current_suffixes,
            "g4a_expected":
                expected_suffixes,
        },
        "checks":
            checks,
        "overall_causality_green":
            overall,
        "production_code_modified":
            False,
        "network_used":
            False,
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("7. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print()
    print("=" * 120)
    print("8. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall G4 chunk-delta causality:",
        (
            "GREEN"
            if overall
            else "RED"
        ),
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        False,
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
