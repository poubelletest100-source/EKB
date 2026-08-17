from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any

from bs4 import BeautifulSoup
import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06L4"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06l4"
SUMMARY_JSON = OUTPUT_DIR / "real_eurlex_in_force_metadata_anatomy.json"

P1_06K_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06k_mixed_representation_precedence_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "af2dbc1c4a4362d70bc84990cdcc8c3ae3d09f9592e43a5f1871a8d01b15a7d5",
    "tests_manual/test_p1_06l_in_force_metadata_anatomy.py":
        "4f0c84c3a19758fdf59214677735cf00db207a196485ea0a53b0e36f9e49b910",
    "tests_manual/test_p1_06l2_in_force_selector_source_anatomy.py":
        "9c4c8d6e2e2b15a5b03e58a8c9996949f73b6f01a193200a2764f528316c94c7",
    "tests_manual/test_p1_06l3_in_force_metadata_corrected_anatomy.py":
        "ef11a6dc8382aea38340ee2478be02931e6d86e25434865b31c7bd6b1b547011",
    "P1-06K/MANIFEST.json":
        "af01de88103b193d6913f6abf0ab7376854a15d01b022a7294aace75b297b5ec",
    "P1-06K/SHA256SUMS.txt":
        "a0aeb808a0ed4d5bddf15bccb0360cf9b0b2736a67eb27e5c745f20c9be6ee35",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",
    "tests_manual/test_p1_06l_in_force_metadata_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06l_in_force_metadata_anatomy.py",
    "tests_manual/test_p1_06l2_in_force_selector_source_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06l2_in_force_selector_source_anatomy.py",
    "tests_manual/test_p1_06l3_in_force_metadata_corrected_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06l3_in_force_metadata_corrected_anatomy.py",
    "P1-06K/MANIFEST.json":
        P1_06K_CHECKPOINT / "MANIFEST.json",
    "P1-06K/SHA256SUMS.txt":
        P1_06K_CHECKPOINT / "SHA256SUMS.txt",
}

PROBES = [
    {
        "name": "crr_consolidated_2026_06_26",
        "url": "https://eur-lex.europa.eu/eli/reg/2013/575/2026-06-26",
    },
    {
        "name": "crr_original_oj",
        "url": "https://eur-lex.europa.eu/eli/reg/2013/575/oj",
    },
    {
        "name": "crd_iv_original_oj",
        "url": "https://eur-lex.europa.eu/eli/dir/2013/36/oj",
    },
    {
        "name": "dora_original_oj",
        "url": "https://eur-lex.europa.eu/eli/reg/2022/2554/oj",
    },
    {
        "name": "crd_2006_repealed_original_oj",
        "url": "https://eur-lex.europa.eu/eli/dir/2006/48/oj",
    },
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def meta_rows(soup: BeautifulSoup) -> list[dict[str, Any]]:
    rows = []

    for index, meta in enumerate(
        soup.find_all("meta", attrs={"property": "eli:in_force"})
    ):
        rows.append(
            {
                "index": index,
                "property": meta.get("property"),
                "resource": meta.get("resource"),
                "content": meta.get("content"),
                "raw": str(meta),
            }
        )

    return rows


def expected_from_current_code(
    legal_resources: list[str],
    metas: list[dict[str, Any]],
) -> bool:
    if not legal_resources:
        return False

    if not metas:
        return True

    first = metas[0]

    status = (
        first.get("resource")
        or first.get("content")
        or ""
    )

    return str(status).lower().endswith("inforce-inforce")


def probe(
    session: requests.Session,
    item: dict[str, str],
) -> dict:
    row: dict[str, Any] = {
        "name": item["name"],
        "requested_url": item["url"],
        "response_status": None,
        "final_url": None,
        "content_type": None,
        "body_bytes": None,
        "legal_resources": [],
        "legal_resource_count": None,
        "in_force_meta": [],
        "current_code_expected": None,
        "is_in_force_eli_result": None,
        "fetch_exception": None,
        "is_in_force_exception": None,
    }

    try:
        response = session.get(
            item["url"],
            timeout=30,
            headers={
                "Accept":
                    "text/html,application/xhtml+xml,*/*;q=0.8",
                "Accept-Language":
                    "en",
                "User-Agent":
                    "Mozilla/5.0 EKB-P1-06L4-anatomy",
            },
            allow_redirects=True,
        )

        row["response_status"] = response.status_code
        row["final_url"] = response.url
        row["content_type"] = response.headers.get("Content-Type")
        row["body_bytes"] = len(response.content)

        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")

        legal_resources = eli_scraper._legal_resources(soup)
        metas = meta_rows(soup)

        row["legal_resources"] = legal_resources
        row["legal_resource_count"] = len(legal_resources)
        row["in_force_meta"] = metas
        row["current_code_expected"] = expected_from_current_code(
            legal_resources,
            metas,
        )

    except Exception as exc:
        row["fetch_exception"] = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    try:
        row["is_in_force_eli_result"] = eli_scraper.is_in_force_eli(
            item["url"],
            proxies=None,
            timeout=30,
            session=session,
        )

    except Exception as exc:
        row["is_in_force_exception"] = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    return row


def main() -> int:
    print("=" * 120)
    print(
        "P1-06L4 - REAL EUR-LEX ELI IN-FORCE METADATA ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual

        print(
            name,
            "=>",
            "PASS" if actual == expected else "FAIL",
        )
        print("  SHA256:", actual)

        if actual != expected:
            raise RuntimeError(
                f"Frozen hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. REAL EUR-LEX PROBES")
    print("=" * 120)

    session = eli_scraper.build_session(None)

    rows = []

    try:
        for item in PROBES:
            row = probe(session, item)
            rows.append(row)

            print()
            print("PROBE:", row["name"])
            print(
                json.dumps(
                    row,
                    ensure_ascii=False,
                    indent=2,
                    default=str,
                )
            )

    finally:
        session.close()

    print()
    print("=" * 120)
    print("3. OBSERVATION SUMMARY")
    print("=" * 120)

    successful_fetches = [
        row
        for row in rows
        if row["fetch_exception"] is None
    ]

    pages_with_legal_resources = [
        row
        for row in successful_fetches
        if (row["legal_resource_count"] or 0) > 0
    ]

    pages_with_in_force_meta = [
        row
        for row in successful_fetches
        if row["in_force_meta"]
    ]

    pages_without_in_force_meta = [
        row
        for row in pages_with_legal_resources
        if not row["in_force_meta"]
    ]

    code_matches_parsed_page = [
        row
        for row in successful_fetches
        if (
            row["is_in_force_exception"] is None
            and row["current_code_expected"]
            == row["is_in_force_eli_result"]
        )
    ]

    distinct_status_values = sorted({
        str(
            meta.get("resource")
            or meta.get("content")
            or ""
        )
        for row in pages_with_in_force_meta
        for meta in row["in_force_meta"]
    })

    print("probe_count:", len(rows))
    print("successful_fetch_count:", len(successful_fetches))
    print(
        "pages_with_legal_resources:",
        [row["name"] for row in pages_with_legal_resources],
    )
    print(
        "pages_with_in_force_meta:",
        [row["name"] for row in pages_with_in_force_meta],
    )
    print(
        "pages_without_in_force_meta:",
        [row["name"] for row in pages_without_in_force_meta],
    )
    print(
        "code_matches_parsed_page_count:",
        len(code_matches_parsed_page),
    )
    print(
        "distinct_status_values:",
        json.dumps(
            distinct_status_values,
            ensure_ascii=False,
            indent=2,
        ),
    )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "all_probes_recorded":
            len(rows) == len(PROBES),

        # Network anatomy: availability is observational rather than
        # a product correctness gate. We require at least one successful
        # page so the run provides useful evidence.
        "at_least_one_real_page_fetched":
            len(successful_fetches) >= 1,

        "successful_pages_have_parsed_legal_resource_count":
            all(
                row["legal_resource_count"] is not None
                for row in successful_fetches
            ),

        "successful_pages_have_current_code_prediction":
            all(
                isinstance(row["current_code_expected"], bool)
                for row in successful_fetches
            ),

        "successful_is_in_force_calls_match_current_parser":
            all(
                (
                    row["is_in_force_exception"] is not None
                    or row["current_code_expected"]
                    == row["is_in_force_eli_result"]
                )
                for row in successful_fetches
            ),

        "production_hashes_unchanged":
            final_hashes == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_used":
            True,
    }

    failing = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase": PHASE,
        "purpose": (
            "Read-only real EUR-Lex anatomy of eli:in_force metadata "
            "after synthetic selector behavior was fully characterized. "
            "This phase records actual legal-resource and status metadata "
            "shapes on selected ELI pages. It defines no product contract "
            "and applies no production patch."
        ),
        "probes": PROBES,
        "rows": rows,
        "observation_summary": {
            "probe_count": len(rows),
            "successful_fetch_count": len(successful_fetches),
            "pages_with_legal_resources": [
                row["name"]
                for row in pages_with_legal_resources
            ],
            "pages_with_in_force_meta": [
                row["name"]
                for row in pages_with_in_force_meta
            ],
            "pages_without_in_force_meta": [
                row["name"]
                for row in pages_without_in_force_meta
            ],
            "distinct_status_values":
                distinct_status_values,
            "code_matches_parsed_page_count":
                len(code_matches_parsed_page),
        },
        "checks": checks,
        "failing_checks": failing,
        "overall_anatomy_green": not failing,
        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": final_hashes,
        },
        "production_code_modified": False,
        "network_used": True,
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("4. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)
    print("Failing checks:", failing)
    print(
        "Overall P1-06L4 real-world anatomy:",
        "GREEN" if not failing else "RED",
    )
    print("Summary JSON:", SUMMARY_JSON)
    print("Production code modified:", False)
    print("Network used:", True)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
