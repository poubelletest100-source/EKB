from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any

from bs4 import BeautifulSoup
import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06L5"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06l5"
SUMMARY_JSON = OUTPUT_DIR / "repealed_consolidated_status_anatomy.json"

P1_06K_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06k_mixed_representation_precedence_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "af2dbc1c4a4362d70bc84990cdcc8c3ae3d09f9592e43a5f1871a8d01b15a7d5",
    "tests_manual/test_p1_06l4_real_eurlex_in_force_metadata_anatomy.py":
        "95551aa52620ad9712036f10da6141c02319a4a7668ab4881050d941d35dbf9f",
    "P1-06K/MANIFEST.json":
        "af01de88103b193d6913f6abf0ab7376854a15d01b022a7294aace75b297b5ec",
    "P1-06K/SHA256SUMS.txt":
        "a0aeb808a0ed4d5bddf15bccb0360cf9b0b2736a67eb27e5c745f20c9be6ee35",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",
    "tests_manual/test_p1_06l4_real_eurlex_in_force_metadata_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06l4_real_eurlex_in_force_metadata_anatomy.py",
    "P1-06K/MANIFEST.json":
        P1_06K_CHECKPOINT / "MANIFEST.json",
    "P1-06K/SHA256SUMS.txt":
        P1_06K_CHECKPOINT / "SHA256SUMS.txt",
}

PROBES = [
    {
        "name": "crr_current_consolidated",
        "role": "positive_current_consolidated",
        "url": "https://eur-lex.europa.eu/eli/reg/2013/575/2026-06-26",
    },
    {
        "name": "crr_original_oj",
        "role": "positive_current_original",
        "url": "https://eur-lex.europa.eu/eli/reg/2013/575/oj",
    },
    {
        "name": "crd_2006_repealed_consolidated",
        "role": "critical_repealed_consolidated",
        "url": "https://eur-lex.europa.eu/eli/dir/2006/48/2014-01-01",
    },
    {
        "name": "crd_2006_repealed_original_oj",
        "role": "critical_repealed_original",
        "url": "https://eur-lex.europa.eu/eli/dir/2006/48/oj",
    },
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def in_force_meta_rows(soup: BeautifulSoup) -> list[dict[str, Any]]:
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


def current_code_prediction(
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


def normalized_text(soup: BeautifulSoup) -> str:
    return re.sub(
        r"\s+",
        " ",
        soup.get_text(" ", strip=True),
    )


def text_markers(text: str) -> dict[str, bool]:
    lower = text.lower()

    return {
        "contains_no_longer_in_force":
            "no longer in force" in lower,
        "contains_not_in_force":
            "not in force" in lower,
        "contains_repealed_by":
            "repealed by" in lower,
        "contains_access_initial_legal_act":
            "access initial legal act" in lower,
        "contains_consolidated_text":
            "consolidated text" in lower,
    }


def probe(
    session: requests.Session,
    item: dict[str, str],
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "name": item["name"],
        "role": item["role"],
        "requested_url": item["url"],
        "response_status": None,
        "final_url": None,
        "content_type": None,
        "body_bytes": None,
        "legal_resources": [],
        "legal_resource_count": None,
        "in_force_meta": [],
        "text_markers": {},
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
                    "Mozilla/5.0 EKB-P1-06L5-anatomy",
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
        metas = in_force_meta_rows(soup)
        text = normalized_text(soup)

        row["legal_resources"] = legal_resources
        row["legal_resource_count"] = len(legal_resources)
        row["in_force_meta"] = metas
        row["text_markers"] = text_markers(text)
        row["current_code_expected"] = current_code_prediction(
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
        "P1-06L5 - REAL EUR-LEX REPEALED CONSOLIDATED "
        "STATUS ANATOMY"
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
    print("2. REAL EUR-LEX STATUS PROBES")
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

    by_name = {
        row["name"]: row
        for row in rows
    }

    current_cons = by_name["crr_current_consolidated"]
    current_oj = by_name["crr_original_oj"]
    repealed_cons = by_name["crd_2006_repealed_consolidated"]
    repealed_oj = by_name["crd_2006_repealed_original_oj"]

    print()
    print("=" * 120)
    print("3. CRITICAL COMPARISON")
    print("=" * 120)

    comparison = {
        "current_pair": {
            "consolidated_meta_count":
                len(current_cons["in_force_meta"]),
            "consolidated_result":
                current_cons["is_in_force_eli_result"],
            "original_meta":
                current_oj["in_force_meta"],
            "original_result":
                current_oj["is_in_force_eli_result"],
        },
        "repealed_pair": {
            "consolidated_meta_count":
                len(repealed_cons["in_force_meta"]),
            "consolidated_result":
                repealed_cons["is_in_force_eli_result"],
            "consolidated_text_markers":
                repealed_cons["text_markers"],
            "original_meta":
                repealed_oj["in_force_meta"],
            "original_result":
                repealed_oj["is_in_force_eli_result"],
            "original_text_markers":
                repealed_oj["text_markers"],
        },
        "critical_pattern": {
            "repealed_original_explicit_false":
                (
                    repealed_oj["is_in_force_exception"] is None
                    and repealed_oj["is_in_force_eli_result"] is False
                    and bool(repealed_oj["in_force_meta"])
                ),
            "repealed_consolidated_missing_meta":
                (
                    repealed_cons["fetch_exception"] is None
                    and repealed_cons["legal_resource_count"]
                    and not repealed_cons["in_force_meta"]
                ),
            "repealed_consolidated_currently_true":
                (
                    repealed_cons["is_in_force_exception"] is None
                    and repealed_cons["is_in_force_eli_result"] is True
                ),
        },
    }

    print(
        json.dumps(
            comparison,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    successful_rows = [
        row
        for row in rows
        if row["fetch_exception"] is None
    ]

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "all_four_probes_recorded":
            len(rows) == 4,

        "all_four_pages_fetched":
            len(successful_rows) == 4,

        "all_fetched_pages_have_legal_resources":
            all(
                (row["legal_resource_count"] or 0) > 0
                for row in successful_rows
            ),

        "current_code_prediction_matches_runtime":
            all(
                (
                    row["is_in_force_exception"] is None
                    and row["current_code_expected"]
                    == row["is_in_force_eli_result"]
                )
                for row in successful_rows
            ),

        # These are anatomy observations, not yet desired-product assertions.
        "critical_pattern_recorded":
            all(
                isinstance(value, bool)
                for value in comparison["critical_pattern"].values()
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
            "Read-only real EUR-Lex anatomy comparing current and repealed "
            "acts across consolidated and original/OJ ELI representations. "
            "The goal is to determine whether missing eli:in_force metadata "
            "on consolidated pages can coexist with an explicit not-in-force "
            "status on the same act's OJ representation. No product contract "
            "is imposed in this phase."
        ),
        "probes": PROBES,
        "rows": rows,
        "comparison": comparison,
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
        "Overall P1-06L5 anatomy:",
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
