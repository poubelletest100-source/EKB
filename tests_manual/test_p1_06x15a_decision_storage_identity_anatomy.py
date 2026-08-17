from __future__ import annotations

"""
P1-06X15A — REAL DECISION CELEX STORAGE-IDENTITY ANATOMY

Read-only real-network diagnostic for historical X12 anomaly:
    requested CELEX 32014D0077
    historical returned folder 22014D0077

No acquisition/download manifestations. No production corpus write.

The diagnostic:
- freezes current X14 production hashes;
- requires X14D repair pack semantic GREEN;
- resolves Decision 2014/77 using current find_eli();
- fetches only the selected ELI landing page;
- records redirect/final URL and eli:id_local metadata;
- applies current _extract_celex_from_eli_page();
- compares requested CELEX, selected ELI base identity, and extracted storage CELEX;
- prints current extractor source.

This is anatomy only. Do not patch from assumptions.
"""

from hashlib import sha256
import inspect
import json
from pathlib import Path
import re
import sys
from typing import Any

from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import eli_scraper


EXPECTED_HASHES = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "2cfc63b91095567579e623d4ab9a7c75528804774fab926d40990da4cc237a36",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "tests_manual/test_p1_06x14d_targeted_reacquisition_campaign.py":
        "4b492c139776259368225e227768c107ab1f290c30815e3cec252aa8852c52d3",
}

X14D_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06x14d"
    / "campaign_summary.json"
)

OUTPUT_JSON = (
    ROOT
    / "tests_manual"
    / "p1_06x15a_decision_storage_identity_anatomy.json"
)

REQUESTED_CELEX = "32014D0077"
DOC_TYPE = "Decision"
YEAR = 2014
NUMBER = 77
HISTORICAL_FOLDER = "22014D0077"

ELI_RE = re.compile(
    r"/eli/"
    r"(?P<kind>"
    r"reg(?:_impl|_del)?"
    r"|dir(?:_impl|_del)?"
    r"|dec(?:_impl|_del)?"
    r")/"
    r"(?P<year>\d{4})/"
    r"(?P<number>\d+)"
    r"(?:/|$)",
    re.IGNORECASE,
)

ELI_KIND_TO_CELEX_KIND = {
    "reg": "R",
    "reg_impl": "R",
    "reg_del": "R",
    "dir": "L",
    "dir_impl": "L",
    "dir_del": "L",
    "dec": "D",
    "dec_impl": "D",
    "dec_del": "D",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def eli_base_celex(
    eli_url: str | None,
) -> str | None:
    if not eli_url:
        return None

    match = ELI_RE.search(
        str(eli_url)
    )
    if not match:
        return None

    kind = ELI_KIND_TO_CELEX_KIND.get(
        match.group("kind").lower()
    )
    if kind is None:
        return None

    return (
        "3"
        + match.group("year")
        + kind
        + f"{int(match.group('number')):04d}"
    )


def x14d_gate() -> tuple[
    bool,
    dict[str, Any],
]:
    if not X14D_SUMMARY.is_file():
        return False, {
            "reason":
                "missing X14D summary",
            "path":
                str(X14D_SUMMARY),
        }

    payload = json.loads(
        X14D_SUMMARY.read_text(
            encoding="utf-8"
        )
    )

    gate = (
        payload.get("phase")
        == "P1-06X14D"
        and payload.get(
            "status_counts"
        )
        == {
            "SUCCESS": 7
        }
        and payload.get(
            "success_count"
        )
        == 7
        and payload.get(
            "target_count"
        )
        == 7
        and payload.get(
            "unique_folder_count"
        )
        == 7
        and payload.get(
            "zero_folder_collisions"
        )
        is True
        and payload.get(
            "identities_exact"
        )
        is True
        and payload.get(
            "artifacts_green"
        )
        is True
        and payload.get(
            "repair_pack_ready"
        )
        is True
        and payload.get(
            "production_code_modified"
        )
        is False
        and payload.get(
            "production_corpus_modified"
        )
        is False
        and payload.get(
            "historical_x12_modified"
        )
        is False
    )

    return gate, {
        "phase":
            payload.get("phase"),
        "status_counts":
            payload.get("status_counts"),
        "success_count":
            payload.get("success_count"),
        "unique_folder_count":
            payload.get("unique_folder_count"),
        "zero_folder_collisions":
            payload.get("zero_folder_collisions"),
        "identities_exact":
            payload.get("identities_exact"),
        "artifacts_green":
            payload.get("artifacts_green"),
        "repair_pack_ready":
            payload.get("repair_pack_ready"),
    }


def collect_id_local(
    soup: BeautifulSoup,
) -> list[dict[str, Any]]:
    rows = []

    for tag in soup.find_all(
        "meta",
        attrs={
            "property":
                "eli:id_local"
        },
    ):
        rows.append(
            {
                "content":
                    tag.get(
                        "content"
                    ),
                "resource":
                    tag.get(
                        "resource"
                    ),
                "name":
                    tag.get(
                        "name"
                    ),
                "raw":
                    str(tag),
            }
        )

    return rows


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X15A — REAL DECISION CELEX STORAGE-IDENTITY ANATOMY"
    )
    print("=" * 120)

    print()
    print("1. FROZEN X14 / X14D GATES")
    print("-" * 120)

    hashes_ok = True

    for relative, expected in (
        EXPECTED_HASHES.items()
    ):
        path = ROOT / relative
        actual = (
            digest(path)
            if path.is_file()
            else None
        )
        passed = (
            actual == expected
        )

        hashes_ok = (
            hashes_ok
            and passed
        )

        print(
            f"{relative}: "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print(
            "  expected:",
            expected,
        )
        print(
            "  actual:  ",
            actual,
        )

    x14d_ok, x14d_summary = (
        x14d_gate()
    )

    print(
        "X14D repair-pack semantic gate:",
        "PASS"
        if x14d_ok
        else "FAIL",
    )
    print(
        "  X14D:",
        x14d_summary,
    )

    if not (
        hashes_ok
        and x14d_ok
    ):
        print(
            "P1-06X15A: ABORT — frozen X14D baseline not established."
        )
        return 2

    print()
    print("2. CURRENT SOURCE / CANDIDATE CONTRACT")
    print("-" * 120)

    candidates = list(
        eli_scraper._eli_candidates(
            DOC_TYPE
        )
    )

    extractor_source = (
        inspect.getsource(
            eli_scraper._extract_celex_from_eli_page
        )
    )

    scrape_source = (
        inspect.getsource(
            eli_scraper.scrape_eli_content
        )
    )

    print(
        "Decision candidates:",
        candidates,
    )
    print(
        "_extract_celex_from_eli_page signature:",
        inspect.signature(
            eli_scraper._extract_celex_from_eli_page
        ),
    )
    print(
        "scrape_eli_content source uses extractor:",
        "_extract_celex_from_eli_page("
        in scrape_source,
    )
    print(
        "scrape_eli_content builds doc_path from celex_id:",
        (
            "Path(output_path) / celex_id"
            in scrape_source
        ),
    )

    print()
    print(
        "CURRENT _extract_celex_from_eli_page SOURCE:"
    )
    print("-" * 120)
    print(
        extractor_source
    )

    print()
    print("3. REAL CURRENT DECISION RESOLUTION")
    print("-" * 120)

    selected_eli = None
    selected_exception = None

    try:
        selected_eli = (
            eli_scraper.find_eli(
                DOC_TYPE,
                YEAR,
                NUMBER,
            )
        )
    except Exception as exc:
        status = getattr(
            exc,
            "status",
            None,
        )
        cause = getattr(
            exc,
            "cause",
            None,
        )

        selected_exception = {
            "type":
                type(exc).__name__,
            "message":
                str(exc),
            "resolution_status":
                getattr(
                    status,
                    "value",
                    None,
                ),
            "cause_type":
                (
                    type(cause).__name__
                    if cause is not None
                    else None
                ),
            "cause_message":
                (
                    str(cause)
                    if cause is not None
                    else None
                ),
        }

    selected_base = (
        eli_base_celex(
            selected_eli
        )
    )

    print(
        "requested CELEX:",
        REQUESTED_CELEX,
    )
    print(
        "historical bad folder:",
        HISTORICAL_FOLDER,
    )
    print(
        "selected ELI:",
        selected_eli,
    )
    print(
        "selected ELI base CELEX:",
        selected_base,
    )
    print(
        "selected identity matches request:",
        selected_base
        == REQUESTED_CELEX,
    )
    print(
        "resolution exception:",
        selected_exception,
    )

    if (
        selected_eli is None
        or selected_exception is not None
    ):
        payload = {
            "phase":
                "P1-06X15A",
            "requested_celex":
                REQUESTED_CELEX,
            "historical_folder":
                HISTORICAL_FOLDER,
            "decision_candidates":
                candidates,
            "selected_eli":
                selected_eli,
            "selected_base_celex":
                selected_base,
            "resolution_exception":
                selected_exception,
            "landing_page_fetched":
                False,
            "production_code_modified":
                False,
            "production_corpus_modified":
                False,
            "external_network_used":
                True,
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
            "P1-06X15A: RESOLUTION BLOCKER — "
            "cannot inspect storage identity until Decision resolves."
        )
        return 1

    print()
    print("4. REAL SELECTED ELI LANDING PAGE")
    print("-" * 120)

    session = (
        eli_scraper.build_session(
            None
        )
    )

    try:
        response = session.get(
            selected_eli,
            timeout=config.REQUEST_TIMEOUT,
            headers={
                "Accept":
                    "text/html,"
                    "application/xhtml+xml,"
                    "*/*;q=0.8"
            },
        )
        response.raise_for_status()

        final_url = str(
            response.url
        )

        soup = BeautifulSoup(
            response.content,
            "lxml",
        )

        id_local_rows = (
            collect_id_local(
                soup
            )
        )

        extracted_celex = (
            eli_scraper._extract_celex_from_eli_page(
                soup
            )
        )

    finally:
        session.close()

    final_base = (
        eli_base_celex(
            final_url
        )
    )

    print(
        "HTTP status:",
        response.status_code,
    )
    print(
        "requested selected ELI URL:",
        selected_eli,
    )
    print(
        "final response URL:",
        final_url,
    )
    print(
        "final URL base CELEX:",
        final_base,
    )
    print(
        "redirected:",
        final_url
        != selected_eli,
    )
    print(
        "eli:id_local meta count:",
        len(
            id_local_rows
        ),
    )

    for index, row in enumerate(
        id_local_rows,
        start=1,
    ):
        print()
        print(
            f"eli:id_local #{index}"
        )
        print(
            "  content:",
            row[
                "content"
            ],
        )
        print(
            "  resource:",
            row[
                "resource"
            ],
        )
        print(
            "  raw:",
            row[
                "raw"
            ],
        )

    print()
    print(
        "_extract_celex_from_eli_page result:",
        extracted_celex,
    )
    print(
        "extracted CELEX equals requested:",
        extracted_celex
        == REQUESTED_CELEX,
    )
    print(
        "extracted CELEX equals historical bad folder:",
        extracted_celex
        == HISTORICAL_FOLDER,
    )

    selected_identity_green = (
        selected_base
        == REQUESTED_CELEX
    )

    final_url_identity_green = (
        final_base
        in {
            None,
            REQUESTED_CELEX,
        }
    )

    storage_identity_green = (
        extracted_celex
        == REQUESTED_CELEX
    )

    historical_reproduced = (
        extracted_celex
        == HISTORICAL_FOLDER
    )

    print()
    print("5. DIAGNOSIS")
    print("-" * 120)
    print(
        "Selected ELI legal identity GREEN:",
        selected_identity_green,
    )
    print(
        "Final landing URL legal identity compatible:",
        final_url_identity_green,
    )
    print(
        "Storage CELEX extraction GREEN:",
        storage_identity_green,
    )
    print(
        "Historical 22014D0077 reproduced:",
        historical_reproduced,
    )

    payload = {
        "phase":
            "P1-06X15A",
        "requested_celex":
            REQUESTED_CELEX,
        "historical_folder":
            HISTORICAL_FOLDER,
        "decision_candidates":
            candidates,
        "selected_eli":
            selected_eli,
        "selected_base_celex":
            selected_base,
        "selected_identity_green":
            selected_identity_green,
        "landing": {
            "status_code":
                response.status_code,
            "final_url":
                final_url,
            "final_base_celex":
                final_base,
            "redirected":
                final_url
                != selected_eli,
            "id_local":
                id_local_rows,
        },
        "extracted_celex":
            extracted_celex,
        "storage_identity_green":
            storage_identity_green,
        "historical_reproduced":
            historical_reproduced,
        "extractor_source":
            extractor_source,
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "external_network_used":
            True,
        "acquisition_download_invoked":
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
        OUTPUT_JSON.relative_to(
            ROOT
        ),
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Production corpus modified:",
        False,
    )
    print(
        "Acquisition/download invoked:",
        False,
    )

    print()
    print("6. RESULT")
    print("-" * 120)

    if not selected_identity_green:
        print(
            "P1-06X15A: RESOLVER IDENTITY RED — "
            "Decision resolver itself selected a foreign legal identity."
        )
        return 1

    if not storage_identity_green:
        print(
            "P1-06X15A: STORAGE IDENTITY RED — "
            "resolver selected the correct act but current CELEX extraction "
            "would name the acquisition folder with a different local identity."
        )
        return 1

    print(
        "P1-06X15A: GREEN — current Decision resolution and storage CELEX "
        "extraction both preserve 32014D0077."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
