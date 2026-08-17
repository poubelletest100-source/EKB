from __future__ import annotations

"""
P1-06X15C — REAL DECISION ELI NAMESPACE DISAMBIGUATION

Purpose
-------
Reclassify the X15A/X15B finding correctly.

For requested CELEX 32014D0077, compare real EUR-Lex namespaces:
- /eli/dec/2014/77/oj
- /eli/dec_impl/2014/77/oj
- /eli/dec_del/2014/77/oj

For each candidate:
- HTTP status
- final URL
- landing-page eli:id_local values
- production _extract_celex_from_eli_page() result

Also records current _eli_candidates("Decision") and current find_eli() result.

No manifestation acquisition. No production writes.
"""

from hashlib import sha256
import inspect
import json
from pathlib import Path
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
    "tests_manual/test_p1_06x15a_decision_storage_identity_anatomy.py":
        "8f9e5cbe91670d1849dfb5f2593a48604c1302d46238eca511132838c0c3d93b",
    "tests_manual/test_p1_06x15b_eli_authoritative_storage_celex_red.py":
        "7781ef399238d308f23225b31baabbde365fe3db1e8a0de77ac31ec98b359603",
}

OUTPUT_JSON = (
    ROOT
    / "tests_manual"
    / "p1_06x15c_decision_eli_namespace_disambiguation.json"
)

REQUESTED_CELEX = "32014D0077"
DOC_TYPE = "Decision"
YEAR = 2014
NUMBER = 77

TOKENS = [
    "dec",
    "dec_impl",
    "dec_del",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def id_local_rows(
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
                    tag.get("content"),
                "resource":
                    tag.get("resource"),
                "raw":
                    str(tag),
            }
        )

    return rows


def probe_candidate(
    token: str,
) -> dict[str, Any]:
    url = (
        f"{config.ELI_BASE_URL}/"
        f"{token}/"
        f"{YEAR}/"
        f"{NUMBER}/oj"
    )

    session = (
        eli_scraper.build_session(
            None
        )
    )

    try:
        try:
            response = session.get(
                url,
                timeout=config.REQUEST_TIMEOUT,
                headers={
                    "Accept":
                        "text/html,"
                        "application/xhtml+xml,"
                        "*/*;q=0.8"
                },
            )
        except Exception as exc:
            return {
                "token":
                    token,
                "request_url":
                    url,
                "http_status":
                    None,
                "final_url":
                    None,
                "id_local":
                    [],
                "extracted_celex":
                    None,
                "exception": {
                    "type":
                        type(exc).__name__,
                    "message":
                        str(exc),
                },
            }

        status = (
            response.status_code
        )

        if status >= 400:
            return {
                "token":
                    token,
                "request_url":
                    url,
                "http_status":
                    status,
                "final_url":
                    str(
                        response.url
                    ),
                "id_local":
                    [],
                "extracted_celex":
                    None,
                "exception":
                    None,
            }

        soup = BeautifulSoup(
            response.content,
            "lxml",
        )

        rows = id_local_rows(
            soup
        )

        extracted = (
            eli_scraper._extract_celex_from_eli_page(
                soup
            )
        )

        return {
            "token":
                token,
            "request_url":
                url,
            "http_status":
                status,
            "final_url":
                str(
                    response.url
                ),
            "id_local":
                rows,
            "extracted_celex":
                extracted,
            "matches_requested":
                extracted
                == REQUESTED_CELEX,
            "exception":
                None,
        }

    finally:
        session.close()


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X15C — REAL DECISION ELI NAMESPACE DISAMBIGUATION"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH GATES")
    print("-" * 120)

    hashes_ok = True

    for relative, expected in (
        EXPECTED_HASHES.items()
    ):
        path = (
            ROOT
            / relative
        )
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

    if not hashes_ok:
        print(
            "P1-06X15C: ABORT — frozen baseline changed."
        )
        return 2

    print()
    print("2. CURRENT DECISION RESOLVER CONTRACT")
    print("-" * 120)

    current_candidates = list(
        eli_scraper._eli_candidates(
            DOC_TYPE
        )
    )

    print(
        "current _eli_candidates('Decision'):",
        current_candidates,
    )
    print(
        "find_eli source references _find_eli_once:",
        "_find_eli_once("
        in inspect.getsource(
            eli_scraper.find_eli
        ),
    )

    current_selected = None
    current_exception = None

    try:
        current_selected = (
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
        current_exception = {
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
        }

    print(
        "current find_eli selected:",
        current_selected,
    )
    print(
        "current find_eli exception:",
        current_exception,
    )

    print()
    print("3. REAL ELI NAMESPACE PROBES")
    print("-" * 120)

    rows = [
        probe_candidate(
            token
        )
        for token in TOKENS
    ]

    for row in rows:
        print()
        print(
            row[
                "token"
            ]
        )
        print(
            "  request URL:",
            row[
                "request_url"
            ],
        )
        print(
            "  HTTP status:",
            row[
                "http_status"
            ],
        )
        print(
            "  final URL:",
            row[
                "final_url"
            ],
        )
        print(
            "  eli:id_local:",
            row[
                "id_local"
            ],
        )
        print(
            "  extracted CELEX:",
            row[
                "extracted_celex"
            ],
        )
        print(
            "  matches requested 32014D0077:",
            row.get(
                "matches_requested"
            ),
        )
        print(
            "  exception:",
            row[
                "exception"
            ],
        )

    exact_matches = [
        row
        for row in rows
        if row.get(
            "matches_requested"
        )
        is True
    ]

    dec_row = next(
        row
        for row in rows
        if row[
            "token"
        ]
        == "dec"
    )

    impl_row = next(
        row
        for row in rows
        if row[
            "token"
        ]
        == "dec_impl"
    )

    dec_maps_foreign = (
        dec_row.get(
            "extracted_celex"
        )
        not in {
            None,
            REQUESTED_CELEX,
        }
    )

    impl_maps_requested = (
        impl_row.get(
            "extracted_celex"
        )
        == REQUESTED_CELEX
    )

    current_selected_is_dec = (
        current_selected is not None
        and "/eli/dec/"
        in current_selected
    )

    print()
    print("4. DIAGNOSIS")
    print("-" * 120)
    print(
        "exact namespace matches:",
        [
            row[
                "token"
            ]
            for row in exact_matches
        ],
    )
    print(
        "/dec/ maps to a different CELEX:",
        dec_maps_foreign,
    )
    print(
        "/dec_impl/ maps to requested CELEX:",
        impl_maps_requested,
    )
    print(
        "current find_eli selects /dec/:",
        current_selected_is_dec,
    )

    identity_parser_blind_spot = (
        dec_maps_foreign
        and impl_maps_requested
        and current_selected_is_dec
    )

    print(
        "Decision namespace resolver defect proven:",
        identity_parser_blind_spot,
    )

    payload = {
        "phase":
            "P1-06X15C",
        "requested_celex":
            REQUESTED_CELEX,
        "current_candidates":
            current_candidates,
        "current_selected":
            current_selected,
        "current_exception":
            current_exception,
        "namespace_probes":
            rows,
        "exact_namespace_matches":
            [
                row[
                    "token"
                ]
                for row in exact_matches
            ],
        "dec_maps_foreign":
            dec_maps_foreign,
        "dec_impl_maps_requested":
            impl_maps_requested,
        "current_selected_is_dec":
            current_selected_is_dec,
        "decision_namespace_resolver_defect_proven":
            identity_parser_blind_spot,
        "production_code_modified":
            False,
        "production_corpus_modified":
            False,
        "acquisition_download_invoked":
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
    print("5. RESULT")
    print("-" * 120)

    if identity_parser_blind_spot:
        print(
            "P1-06X15C: CLEAN PRODUCT RED — Decision ELI namespace "
            "disambiguation is missing: current resolver selects /dec/ "
            "for a requested CELEX whose exact landing identity is under "
            "/dec_impl/."
        )
        return 1

    print(
        "P1-06X15C: DIAGNOSTIC COMPLETE — "
        "review namespace matrix before any patch."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
