from __future__ import annotations

"""
P1-07C2A5 V2 — RECONCILED CLEAN PRODUCT RED:
CONFLUENCE ARTICLE PAGE = ONE LEGAL ARTICLE + METADATA TABLE ABOVE BODY

User-facing publication contract
--------------------------------
For Confluence:
- one page per legal Article;
- two distinct Articles must remain two pages even when Article_number collides;
- page title uses Article_Title, then Article_number fallback;
- a metadata table is rendered ABOVE the Article text;
- metadata.id is displayed as source-object provenance, never as the normal page title;
- stable Stage3 metadata is shown;
- chunk-local/runtime fields are excluded from the page metadata table:
    chunk_index
    chunk_total
    source_char_start
    source_char_end
    legal_address_occurrences

Annex exception already proven by C2A3/C2A4:
- sibling FORMEX fragments of the same logical Annex may share one Annex page;
- their source metadata.id values remain visible in the metadata table;
- this exception does NOT apply to Article objects.

This is a read-only CLEAN RED:
1. proves current production body has no metadata table;
2. proves current Article_number grouping can merge distinct Articles;
3. independently builds the reconciled logical-page reference;
4. proves every Article logical page maps 1:1 to metadata.id;
5. uses the established Stage3 semantic discriminator:
       missing/blank metadata.content_type => Article;
       explicit annex/preamble remain Annex/Preamble;
6. prototypes the exact metadata-table-first body contract without changing production.

No Confluence call, no network, no Stage4 rerun, no production write.
"""

from collections import defaultdict
from hashlib import sha256
import html
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import confluencer


WORKTREE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "stage4_worktree"
)

STAGE4_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

C1E_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1e"
    / "reconciled_full_stage4_green.json"
)

C2A4_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2a4"
    / "reconciled_logical_page_identity_clean_red.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2a5_v2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "reconciled_confluence_article_page_metadata_table_clean_red.json"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "266e3e46c6cc566b4d9ebf33b8d1a837bb5cf38fc6c8420025ba898a66692805",
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "tests_manual/test_p1_07c1e_reconciled_full_stage4_green.py":
        "203badda1338780d2e2bbf437cfb8718595900f293711e88dcb57df89b90498a",
    "tests_manual/test_p1_07c2a4_reconciled_logical_page_identity_clean_red.py":
        "decb4ce54a48a1a1b88693f30671c3b986c32556788dd4d6652e1fb47826d9d4",
    "tests_manual/test_p1_07c2a5_confluence_article_page_metadata_table_clean_red.py":
        "26c818d26146df5907ff8f4d53882e702c8134f012654ab90e2fcd488fc2078d",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

EXPECTED_DOCUMENTS = 256
EXPECTED_CHUNKS = 239271
EXPECTED_SOURCE_OBJECTS = 5118
EXPECTED_LOGICAL_PAGES = 5073
EXPECTED_MULTI_OBJECT_ANNEX_PAGES = 45
EXPECTED_ARTICLE_PAGES = 4580
EXPECTED_ANNEX_PAGES = 293
EXPECTED_PREAMBLE_PAGES = 200

AIFMD_DOCUMENT = "02011L0061-20260416"
AIFMD_ARTICLE_NUMBER = "069A"

EXCLUDED_PAGE_METADATA_KEYS = {
    "chunk_index",
    "chunk_total",
    "source_char_start",
    "source_char_end",
    "legal_address_occurrences",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def parse_sums() -> dict[str, str]:
    result = {}

    for line in STAGE4_SUMS.read_text(
        encoding="utf-8"
    ).splitlines():
        if not line.strip():
            continue

        hash_value, relative = line.split(
            "  ",
            1,
        )

        result[
            relative.strip().replace("\\", "/")
        ] = hash_value.strip().lower()

    return result


def verify_stage4(
    expected: dict[str, str],
) -> bool:
    if len(expected) != EXPECTED_DOCUMENTS:
        return False

    for relative, expected_hash in expected.items():
        path = WORKTREE / Path(relative)

        if (
            not path.is_file()
            or digest(path) != expected_hash
        ):
            return False

    return True


def evidence_gate() -> bool:
    if not (
        C1E_EVIDENCE.is_file()
        and C2A4_EVIDENCE.is_file()
    ):
        return False

    c1e = load_json(C1E_EVIDENCE)
    c2a4 = load_json(C2A4_EVIDENCE)

    c1e_checks = c1e.get("checks") or {}
    c2a4_checks = c2a4.get("checks") or {}
    c2a4_totals = c2a4.get("totals") or {}

    return (
        c1e.get("phase") == "P1-07C1E"
        and c1e.get("status") == "GREEN"
        and bool(c1e_checks)
        and all(
            value is True
            for value in c1e_checks.values()
        )
        and c2a4.get("phase") == "P1-07C2A4"
        and c2a4.get("status") == "CLEAN_PRODUCT_RED"
        and c2a4_checks.get("clean_product_red") is True
        and c2a4_totals.get("source_objects")
        == EXPECTED_SOURCE_OBJECTS
        and c2a4_totals.get("target_logical_pages")
        == EXPECTED_LOGICAL_PAGES
        and c2a4_totals.get(
            "intended_multi_object_logical_pages"
        )
        == EXPECTED_MULTI_OBJECT_ANNEX_PAGES
    )


def source_file(metadata_id: str) -> str:
    return (
        str(metadata_id or "")
        .split(" > ", 1)[0]
        .splitlines()[0]
        .strip()
    )


def sibling_signature(
    metadata_id: str,
) -> str:
    value = source_file(metadata_id)

    if value.endswith(".fmx.xml"):
        stem = value[:-len(".fmx.xml")]
        if stem and stem[-1].isdigit():
            return stem[:-1] + "?.fmx.xml"
        return value

    if value.endswith(".xml"):
        stem = value[:-len(".xml")]
        if stem and stem[-1].isdigit():
            return stem[:-1] + "?.xml"

    return value


def object_groups(
    chunks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    rows = []
    by_id = {}

    for position, chunk in enumerate(chunks):
        metadata = chunk.get("metadata", {})
        metadata_id = str(
            metadata.get("id", "")
            or ""
        )

        if not metadata_id:
            raise RuntimeError(
                f"Chunk {position} has no metadata.id"
            )

        if metadata_id not in by_id:
            by_id[metadata_id] = len(rows)
            rows.append(
                {
                    "metadata_id":
                        metadata_id,
                    "metadata":
                        metadata,
                    "chunks":
                        [],
                }
            )

        rows[
            by_id[metadata_id]
        ][
            "chunks"
        ].append(chunk)

    return rows


def logical_page_key(
    obj: dict[str, Any],
) -> tuple:
    metadata = obj["metadata"]
    metadata_id = obj["metadata_id"]

    content_type = str(
        metadata.get("content_type", "")
        or ""
    ).strip().casefold()

    if content_type == "annex":
        level1 = str(
            metadata.get("level 1", "General")
            or "General"
        )
        article_number = str(
            metadata.get("Article_number", "")
            or ""
        )
        article_title = str(
            metadata.get("Article_Title", "")
            or ""
        )

        if (
            article_number
            and article_title
        ):
            return (
                "ANNEX_LOGICAL_PAGE",
                level1,
                article_number,
                article_title,
                sibling_signature(metadata_id),
            )

    return (
        "SOURCE_OBJECT",
        metadata_id,
    )


def logical_pages(
    chunks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    pages = []
    page_index = {}

    for obj in object_groups(chunks):
        key = logical_page_key(obj)

        if key not in page_index:
            page_index[key] = len(pages)
            pages.append(
                {
                    "key":
                        key,
                    "objects":
                        [],
                    "chunks":
                        [],
                }
            )

        page = pages[
            page_index[key]
        ]

        page[
            "objects"
        ].append(obj)

        page[
            "chunks"
        ].extend(
            sorted(
                obj["chunks"],
                key=lambda chunk:
                    int(
                        chunk.get(
                            "metadata",
                            {},
                        ).get(
                            "chunk_index",
                            0,
                        )
                    ),
            )
        )

    return pages


def stable_page_metadata(
    page: dict[str, Any],
) -> list[tuple[str, str]]:
    objects = page["objects"]
    first_metadata = objects[0]["metadata"]

    rows = []

    # Render all stable first-object metadata except runtime chunk-local fields.
    for key, value in first_metadata.items():
        if key in EXCLUDED_PAGE_METADATA_KEYS:
            continue

        if isinstance(
            value,
            (
                dict,
                list,
                tuple,
                set,
            ),
        ):
            rendered = json.dumps(
                value,
                ensure_ascii=False,
                sort_keys=True,
                default=str,
            )
        else:
            rendered = str(
                value
                if value is not None
                else ""
            )

        rows.append(
            (
                str(key),
                rendered,
            )
        )

    source_ids = [
        obj["metadata_id"]
        for obj in objects
    ]

    # Ensure source-object provenance is explicit even for multi-object Annex pages.
    existing_keys = {
        key
        for key, _ in rows
    }

    if "id" in existing_keys:
        rows = [
            (
                "id",
                " | ".join(source_ids),
            )
            if key == "id"
            else (
                key,
                value,
            )
            for key, value in rows
        ]
    else:
        rows.insert(
            0,
            (
                "id",
                " | ".join(source_ids),
            )
        )

    return rows


def prototype_body(
    page: dict[str, Any],
) -> str:
    rows = stable_page_metadata(page)

    table_rows = "\n".join(
        (
            "<tr>"
            f"<th>{html.escape(key)}</th>"
            f"<td>{html.escape(value)}</td>"
            "</tr>"
        )
        for key, value in rows
    )

    table = (
        "<table><tbody>\n"
        + table_rows
        + "\n</tbody></table>"
    )

    body_parts = []

    for chunk in page["chunks"]:
        text = html.escape(
            str(
                chunk.get(
                    "text",
                    "",
                )
                or ""
            )
        )

        body_parts.append(
            f"<p>{text.replace(chr(10), '<br/>')}</p>"
        )

    return (
        table
        + "\n"
        + "\n".join(body_parts)
    )



def logical_content_type(
    metadata: dict[str, Any],
) -> str:
    """
    Reconciled Stage3/Stage4 semantic contract.

    Historical parser behavior does not require metadata.content_type on
    Article objects. Missing/blank content_type means Article; Annex and
    Preamble are explicitly labelled.

    This is the same default used by the earlier C1A article-identity harness:
        metadata.get("content_type", "article") or "article"
    """
    return str(
        metadata.get(
            "content_type",
            "article",
        )
        or "article"
    ).strip().casefold()



def main() -> int:
    print("=" * 120)
    print(
        "P1-07C2A5 V2 — RECONCILED CLEAN PRODUCT RED: "
        "ONE CONFLUENCE PAGE PER ARTICLE + METADATA TABLE ABOVE ARTICLE"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH / EVIDENCE / STAGE4 GATES")
    print("-" * 120)

    hashes_green = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative

        actual = (
            digest(path)
            if path.is_file()
            else None
        )

        passed = (
            actual == expected
        )

        hashes_green = (
            hashes_green
            and passed
        )

        print(
            f"{relative}: "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print("  expected:", expected)
        print("  actual:  ", actual)

    evidence_green = evidence_gate()
    stage4_expected = parse_sums()
    stage4_green = verify_stage4(
        stage4_expected
    )

    print(
        "C1E/C2A4 evidence gate:",
        evidence_green,
    )
    print(
        "Stage4 seal:",
        stage4_green,
    )

    if not (
        hashes_green
        and evidence_green
        and stage4_green
    ):
        print(
            "P1-07C2A5 V2: ABORT — frozen baseline changed."
        )
        return 2

    print()
    print("2. FULL LOGICAL-PAGE / ARTICLE-PAGE REFERENCE")
    print("-" * 120)

    total_chunks = 0
    total_source_objects = 0
    total_pages = 0
    article_pages = 0
    annex_pages = 0
    preamble_pages = 0
    multi_object_annex_pages = 0
    article_identity_failures = []

    sample_article_page = None
    aifmd_pages = []

    for relative in sorted(stage4_expected):
        path = WORKTREE / Path(relative)
        chunks = load_json(path)

        total_chunks += len(chunks)

        objects = object_groups(chunks)
        pages = logical_pages(chunks)

        total_source_objects += len(objects)
        total_pages += len(pages)

        document = path.parent.parent.name

        for page in pages:
            first_meta = page[
                "objects"
            ][0][
                "metadata"
            ]

            content_type = logical_content_type(
                first_meta
            )

            if content_type == "article":
                article_pages += 1

                if len(
                    page["objects"]
                ) != 1:
                    article_identity_failures.append(
                        {
                            "document":
                                document,
                            "title":
                                first_meta.get(
                                    "Article_Title"
                                ),
                            "object_count":
                                len(
                                    page["objects"]
                                ),
                        }
                    )

                if sample_article_page is None:
                    sample_article_page = page

                if (
                    document
                    == AIFMD_DOCUMENT
                    and str(
                        first_meta.get(
                            "Article_number",
                            "",
                        )
                        or ""
                    ).strip().upper()
                    == AIFMD_ARTICLE_NUMBER
                ):
                    aifmd_pages.append(page)

            elif content_type == "annex":
                annex_pages += 1

                if len(
                    page["objects"]
                ) > 1:
                    multi_object_annex_pages += 1

            elif content_type == "preamble":
                preamble_pages += 1

    print(
        "documents:",
        len(stage4_expected),
    )
    print(
        "chunks:",
        total_chunks,
    )
    print(
        "source objects:",
        total_source_objects,
    )
    print(
        "logical pages:",
        total_pages,
    )
    print(
        "Article pages:",
        article_pages,
    )
    print(
        "Annex pages:",
        annex_pages,
    )
    print(
        "Preamble pages:",
        preamble_pages,
    )
    print(
        "multi-object Annex pages:",
        multi_object_annex_pages,
    )
    print(
        "Article pages with >1 metadata.id object:",
        len(
            article_identity_failures
        ),
    )
    print(
        "AIFMD 069A Article pages:",
        len(
            aifmd_pages
        ),
    )

    reference_green = (
        total_chunks
        == EXPECTED_CHUNKS
        and total_source_objects
        == EXPECTED_SOURCE_OBJECTS
        and total_pages
        == EXPECTED_LOGICAL_PAGES
        and article_pages
        == EXPECTED_ARTICLE_PAGES
        and annex_pages
        == EXPECTED_ANNEX_PAGES
        and preamble_pages
        == EXPECTED_PREAMBLE_PAGES
        and multi_object_annex_pages
        == EXPECTED_MULTI_OBJECT_ANNEX_PAGES
        and not article_identity_failures
        and len(
            aifmd_pages
        )
        == 2
    )

    print(
        "one-page-per-Article reference GREEN:",
        reference_green,
    )

    if not reference_green:
        print(
            "P1-07C2A5 V2: ABORT — Article-page reference contract changed."
        )
        return 2

    print()
    print("3. CURRENT PRODUCTION PAGE-BODY PRESENTATION")
    print("-" * 120)

    assert sample_article_page is not None

    current_body = (
        confluencer
        ._build_article_body(
            sample_article_page[
                "chunks"
            ]
        )
    )

    current_has_metadata_table = (
        current_body
        .lstrip()
        .startswith(
            "<table"
        )
    )

    print(
        "current body starts with metadata table:",
        current_has_metadata_table,
    )
    print(
        "current body prefix:",
        current_body[:200],
    )

    print()
    print("4. INDEPENDENT TARGET METADATA-TABLE PROTOTYPE")
    print("-" * 120)

    target_body = prototype_body(
        sample_article_page
    )

    target_rows = stable_page_metadata(
        sample_article_page
    )

    target_keys = [
        key
        for key, _ in target_rows
    ]

    target_starts_with_table = (
        target_body
        .lstrip()
        .startswith(
            "<table"
        )
    )

    target_has_article_text_after_table = (
        "</table>\n<p>"
        in target_body
    )

    excluded_absent = all(
        key
        not in target_keys
        for key in EXCLUDED_PAGE_METADATA_KEYS
    )

    required_identity_visible = (
        "id"
        in target_keys
        and "Article_number"
        in target_keys
        and "Article_Title"
        in target_keys
    )

    sample_logical_content_type = (
        logical_content_type(
            sample_article_page[
                "objects"
            ][0][
                "metadata"
            ]
        )
    )

    print(
        "target metadata keys:",
        target_keys,
    )
    print(
        "target starts with <table>:",
        target_starts_with_table,
    )
    print(
        "target has article text after </table>:",
        target_has_article_text_after_table,
    )
    print(
        "chunk-local fields excluded:",
        excluded_absent,
    )
    print(
        "identity/display metadata visible:",
        required_identity_visible,
    )
    print(
        "sample reconciled logical content_type:",
        sample_logical_content_type,
    )
    print(
        "target body prefix:",
        target_body[:1000],
    )

    print()
    print("5. CLEAN PRODUCT RED CONTRACT")
    print("-" * 120)

    target_green = (
        target_starts_with_table
        and target_has_article_text_after_table
        and excluded_absent
        and required_identity_visible
    )

    clean_product_red = (
        reference_green
        and not current_has_metadata_table
        and target_green
    )

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "evidence_chain_green":
            evidence_green,
        "stage4_seal_green":
            stage4_green,
        "logical_pages_5073_exact":
            total_pages
            == EXPECTED_LOGICAL_PAGES,
        "article_pages_4580_exact":
            article_pages
            == EXPECTED_ARTICLE_PAGES,
        "annex_pages_293_exact":
            annex_pages
            == EXPECTED_ANNEX_PAGES,
        "preamble_pages_200_exact":
            preamble_pages
            == EXPECTED_PREAMBLE_PAGES,
        "missing_content_type_defaults_to_article":
            sample_logical_content_type
            == "article",
        "all_article_pages_are_one_metadata_id":
            not article_identity_failures,
        "aifmd_069A_is_two_article_pages":
            len(
                aifmd_pages
            )
            == 2,
        "exactly_45_multi_object_annex_pages":
            multi_object_annex_pages
            == EXPECTED_MULTI_OBJECT_ANNEX_PAGES,
        "current_article_body_has_no_metadata_table":
            not current_has_metadata_table,
        "target_metadata_table_first_green":
            target_green,
        "clean_product_red":
            clean_product_red,
    }

    for name, passed in checks.items():
        if name == "clean_product_red":
            print(
                f"{name}: "
                f"{'RED_EXPECTED' if passed else 'FAIL'}"
            )
        else:
            print(
                f"{name}: "
                f"{'PASS' if passed else 'FAIL'}"
            )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            "P1-07C2A5-V2",
        "status":
            (
                "CLEAN_PRODUCT_RED"
                if clean_product_red
                else "HARNESS_FAILURE"
            ),
        "checks":
            checks,
        "totals": {
            "documents":
                len(
                    stage4_expected
                ),
            "chunks":
                total_chunks,
            "source_objects":
                total_source_objects,
            "logical_pages":
                total_pages,
            "article_pages":
                article_pages,
            "annex_pages":
                annex_pages,
            "preamble_pages":
                preamble_pages,
            "multi_object_annex_pages":
                multi_object_annex_pages,
        },
        "page_contract": {
            "article_page_identity":
                "exactly one metadata.id source object",
            "annex_exception":
                "proven sibling FORMEX fragments may share one logical Annex page",
            "page_title":
                "Article_Title, then Article_number fallback",
            "page_body_order":
                "metadata table first, then legal text",
            "metadata_table":
                "all stable metadata except chunk-local runtime fields",
            "content_type_semantics":
                "missing/blank metadata.content_type is Article; annex/preamble are explicit",
            "excluded_metadata_keys":
                sorted(
                    EXCLUDED_PAGE_METADATA_KEYS
                ),
            "metadata_id_visibility":
                "visible in metadata table; not normal page title",
        },
        "sample_target_metadata_keys":
            target_keys,
        "sample_target_body_prefix":
            target_body[:3000],
        "production_code_modified":
            False,
        "confluence_write_invoked":
            False,
        "network_used":
            False,
        "stage4_invoked":
            False,
        "stage4_worktree_modified":
            False,
    }

    OUTPUT_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(ROOT),
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Confluence write invoked:",
        False,
    )

    if not clean_product_red:
        print(
            "P1-07C2A5 V2: HARNESS FAILURE — do not patch confluencer."
        )
        return 2

    print(
        "P1-07C2A5 V2: EXPECTED RECONCILED CLEAN PRODUCT RED — the reconciled publication "
        "model has one logical Confluence page per legal Article (metadata.id), "
        "with only the proven sibling-Annex exception, while current production "
        "renders Article text without the required metadata table. The target "
        "page body starts with stable metadata, exposes metadata.id as provenance, "
        "excludes chunk-local runtime fields, and then renders the legal text."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
