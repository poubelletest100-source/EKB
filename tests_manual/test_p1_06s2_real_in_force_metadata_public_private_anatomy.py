from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper
from modules.http_client import build_session


PHASE = "P1-06S2"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06s2"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "real_in_force_metadata_public_private_anatomy.json"
)

R_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06r_crr_original_pdfa2a_anomaly_resolved_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",

    "tests_manual/test_p1_06s_in_force_public_private_tristate_source_anatomy.py":
        "82610a46c0059b2cf9278ee0263db3665e48141036764e97feaf7e1e4c23a5b7",

    "R/MANIFEST.json":
        "e0bb6ec830cbe0f572230a1ae77b1d2d465f74c60e7463c7fff8bb7d039378e6",

    "R/SHA256SUMS.txt":
        "62888763adc176e56fb2a4528ea3bd5007ae5c983a1b3047c07c503f93e543a0",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06s_in_force_public_private_tristate_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s_in_force_public_private_tristate_source_anatomy.py",

    "R/MANIFEST.json":
        R_CHECKPOINT / "MANIFEST.json",

    "R/SHA256SUMS.txt":
        R_CHECKPOINT / "SHA256SUMS.txt",
}


PROBES = [
    {
        "name": "crr_latest_consolidated",
        "kind": "dated_consolidation",
        "url":
            "http://data.europa.eu/eli/reg/2013/575/2026-06-26",
    },
    {
        "name": "dora_original",
        "kind": "oj_original_expected_current",
        "url":
            "http://data.europa.eu/eli/reg/2022/2554/oj",
    },
    {
        "name": "crd_2006_repealed",
        "kind": "oj_original_expected_repealed",
        "url":
            "http://data.europa.eu/eli/dir/2006/48/oj",
    },
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def meta_rows(soup: BeautifulSoup) -> list[dict[str, Any]]:
    rows = []

    for index, tag in enumerate(
        soup.find_all(
            "meta",
            attrs={
                "property":
                    "eli:in_force",
            },
        )
    ):
        resource = tag.get(
            "resource"
        )
        content = tag.get(
            "content"
        )

        selected = (
            resource
            or content
            or ""
        )

        rows.append(
            {
                "index":
                    index,

                "resource":
                    resource,

                "content":
                    content,

                "selected_value":
                    selected,

                "selected_value_lower":
                    str(
                        selected
                    ).lower(),

                "endswith_inforce_inforce":
                    str(
                        selected
                    )
                    .lower()
                    .endswith(
                        "inforce-inforce"
                    ),

                "attrs": {
                    str(key):
                        (
                            list(value)
                            if isinstance(
                                value,
                                list,
                            )
                            else str(
                                value
                            )
                        )
                    for key, value
                    in tag.attrs.items()
                },
            }
        )

    return rows


def safe_legal_resources(
    soup: BeautifulSoup,
) -> dict[str, Any]:
    try:
        resources = list(
            eli_scraper._legal_resources(
                soup
            )
        )

        return {
            "exception":
                None,

            "count":
                len(
                    resources
                ),

            "first":
                resources[:5],

            "last":
                resources[-5:],
        }

    except Exception as exc:
        return {
            "exception": {
                "type":
                    type(exc).__name__,

                "message":
                    str(exc),
            },

            "count":
                None,

            "first":
                [],

            "last":
                [],
        }


def fetch_anatomy(
    *,
    session,
    probe: dict[str, Any],
) -> dict[str, Any]:
    try:
        response = session.get(
            probe[
                "url"
            ],
            timeout=(20, 120),
            headers={
                "Accept":
                    "text/html,application/xhtml+xml,*/*;q=0.8",
            },
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "lxml",
        )

        metas = meta_rows(
            soup
        )

        legal = safe_legal_resources(
            soup
        )

        return {
            **probe,

            "http_ok":
                True,

            "status_code":
                response.status_code,

            "history": [
                {
                    "status_code":
                        item.status_code,

                    "url":
                        item.url,

                    "location":
                        item.headers.get(
                            "Location"
                        ),
                }
                for item
                in response.history
            ],

            "redirect_count":
                len(
                    response.history
                ),

            "final_url":
                response.url,

            "content_type":
                response.headers.get(
                    "Content-Type"
                ),

            "response_bytes":
                len(
                    response.content
                ),

            "legal_resources":
                legal,

            "in_force_meta_count":
                len(
                    metas
                ),

            "in_force_metas":
                metas,

            "first_meta_selected_value":
                (
                    metas[
                        0
                    ][
                        "selected_value"
                    ]
                    if metas
                    else None
                ),

            "first_meta_code_interpretation":
                (
                    metas[
                        0
                    ][
                        "endswith_inforce_inforce"
                    ]
                    if metas
                    else None
                ),

            "exception":
                None,
        }

    except Exception as exc:
        return {
            **probe,

            "http_ok":
                False,

            "status_code":
                getattr(
                    getattr(
                        exc,
                        "response",
                        None,
                    ),
                    "status_code",
                    None,
                ),

            "history":
                [],

            "redirect_count":
                0,

            "final_url":
                None,

            "content_type":
                None,

            "response_bytes":
                None,

            "legal_resources": {
                "exception":
                    None,
                "count":
                    None,
                "first":
                    [],
                "last":
                    [],
            },

            "in_force_meta_count":
                None,

            "in_force_metas":
                [],

            "first_meta_selected_value":
                None,

            "first_meta_code_interpretation":
                None,

            "exception": {
                "type":
                    type(exc).__name__,

                "message":
                    str(exc),
            },
        }


def call_status_function(
    func,
    *,
    url: str,
) -> dict[str, Any]:
    session = build_session()

    try:
        try:
            result = func(
                url,
                proxies=None,
                timeout=(20, 120),
                session=session,
            )

            exception = None

        except Exception as exc:
            result = None
            exception = {
                "type":
                    type(exc).__name__,

                "message":
                    str(exc),
            }

    finally:
        session.close()

    return {
        "result":
            result,

        "result_repr":
            repr(
                result
            ),

        "result_type":
            type(
                result
            ).__name__,

        "exception":
            exception,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06S2 - REAL IN-FORCE METADATA + PUBLIC/PRIVATE ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[
            name
        ]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        initial_hashes[
            name
        ] = actual

        passed = (
            actual == expected
        )

        print(
            name,
            "=>",
            "PASS"
            if passed
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not passed:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. REAL PAGE METADATA ANATOMY")
    print("=" * 120)

    fetch_session = build_session()
    anatomy_rows = []

    try:
        for probe in PROBES:
            row = fetch_anatomy(
                session=fetch_session,
                probe=probe,
            )

            anatomy_rows.append(
                row
            )

            print()
            print(
                "---",
                probe[
                    "name"
                ],
                "---",
            )

            print(
                json.dumps(
                    row,
                    ensure_ascii=False,
                    indent=2,
                )
            )

    finally:
        fetch_session.close()

    print()
    print("=" * 120)
    print("3. PUBLIC vs PRIVATE REAL STATUS CALLS")
    print("=" * 120)

    status_rows = []

    for probe in PROBES:
        public = call_status_function(
            eli_scraper.is_in_force_eli,
            url=probe[
                "url"
            ],
        )

        private = call_status_function(
            eli_scraper._is_in_force_eli_confirmed,
            url=probe[
                "url"
            ],
        )

        row = {
            **probe,

            "public":
                public,

            "private_confirmed":
                private,

            "same_result":
                (
                    public[
                        "exception"
                    ]
                    is None
                    and private[
                        "exception"
                    ]
                    is None
                    and public[
                        "result"
                    ]
                    == private[
                        "result"
                    ]
                ),
        }

        status_rows.append(
            row
        )

        print()
        print(
            json.dumps(
                row,
                ensure_ascii=False,
                indent=2,
            )
        )

    by_name = {
        row[
            "name"
        ]:
            row
        for row in anatomy_rows
    }

    status_by_name = {
        row[
            "name"
        ]:
            row
        for row in status_rows
    }

    successful_anatomy = [
        row
        for row in anatomy_rows
        if row[
            "http_ok"
        ]
    ]

    explicit_meta_rows = [
        row
        for row in successful_anatomy
        if (
            row[
                "in_force_meta_count"
            ]
            or 0
        )
        > 0
    ]

    multiple_meta_rows = [
        row
        for row in successful_anatomy
        if (
            row[
                "in_force_meta_count"
            ]
            or 0
        )
        > 1
    ]

    meta_values = sorted(
        {
            str(
                meta[
                    "selected_value"
                ]
            )
            for row
            in explicit_meta_rows
            for meta
            in row[
                "in_force_metas"
            ]
        }
    )

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    observations = {
        "probe_count":
            len(
                PROBES
            ),

        "successful_real_page_count":
            len(
                successful_anatomy
            ),

        "explicit_in_force_meta_page_count":
            len(
                explicit_meta_rows
            ),

        "multiple_in_force_meta_page_count":
            len(
                multiple_meta_rows
            ),

        "observed_meta_selected_values":
            meta_values,

        "pages": [
            {
                "name":
                    row[
                        "name"
                    ],

                "url":
                    row[
                        "url"
                    ],

                "final_url":
                    row[
                        "final_url"
                    ],

                "legal_resource_count":
                    row[
                        "legal_resources"
                    ][
                        "count"
                    ],

                "in_force_meta_count":
                    row[
                        "in_force_meta_count"
                    ],

                "in_force_metas":
                    row[
                        "in_force_metas"
                    ],
            }
            for row
            in anatomy_rows
        ],

        "status_results": [
            row
            for row
            in status_rows
        ],

        "crr_public":
            status_by_name.get(
                "crr_latest_consolidated",
                {},
            ).get(
                "public",
                {},
            ).get(
                "result"
            ),

        "crr_private_confirmed":
            status_by_name.get(
                "crr_latest_consolidated",
                {},
            ).get(
                "private_confirmed",
                {},
            ).get(
                "result"
            ),

        "dora_public":
            status_by_name.get(
                "dora_original",
                {},
            ).get(
                "public",
                {},
            ).get(
                "result"
            ),

        "dora_private_confirmed":
            status_by_name.get(
                "dora_original",
                {},
            ).get(
                "private_confirmed",
                {},
            ).get(
                "result"
            ),

        "repealed_public":
            status_by_name.get(
                "crd_2006_repealed",
                {},
            ).get(
                "public",
                {},
            ).get(
                "result"
            ),

        "repealed_private_confirmed":
            status_by_name.get(
                "crd_2006_repealed",
                {},
            ).get(
                "private_confirmed",
                {},
            ).get(
                "result"
            ),
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "at_least_two_real_pages_succeeded":
            len(
                successful_anatomy
            )
            >= 2,

        "at_least_one_real_page_has_legal_resources":
            any(
                (
                    row[
                        "legal_resources"
                    ][
                        "count"
                    ]
                    or 0
                )
                > 0
                for row
                in successful_anatomy
            ),

        "at_least_one_real_in_force_meta_observed":
            len(
                explicit_meta_rows
            )
            >= 1,

        "all_public_calls_completed_for_successful_pages":
            all(
                status_by_name[
                    row[
                        "name"
                    ]
                ][
                    "public"
                ][
                    "exception"
                ]
                is None
                for row
                in successful_anatomy
            ),

        "all_private_calls_completed_for_successful_pages":
            all(
                status_by_name[
                    row[
                        "name"
                    ]
                ][
                    "private_confirmed"
                ][
                    "exception"
                ]
                is None
                for row
                in successful_anatomy
            ),

        "frozen_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_used":
            True,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            PHASE,

        "purpose":
            (
                "Correct the synthetic-fixture limitations of P1-06S by "
                "characterizing real EUR-Lex ELI pages. Record exact "
                "eli:in_force metadata values and multiplicity, confirm "
                "_legal_resources presence, and compare public "
                "is_in_force_eli() with private "
                "_is_in_force_eli_confirmed() on the same real identifiers. "
                "No tri-state contract or product RED is defined yet."
            ),

        "s_harness_limitations": {
            "classification":
                "ANATOMY FIXTURE LIMITATION - NO PRODUCT RED",

            "missing_legal_resources":
                (
                    "P1-06S synthetic HTML did not contain the legal-resource "
                    "metadata required by both status functions, so they returned "
                    "False before interpreting eli:in_force."
                ),

            "non_real_status_literals":
                (
                    "P1-06S used content='true'/'false', while source code expects "
                    "the real ELI status representation whose string form may end "
                    "with 'inforce-inforce'."
                ),
        },

        "real_page_anatomy":
            anatomy_rows,

        "status_calls":
            status_rows,

        "observations":
            observations,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "contract_defined":
            False,

        "production_code_modified":
            False,

        "network_used":
            True,

        "hashes": {
            "expected":
                EXPECTED_HASHES,

            "initial":
                initial_hashes,

            "final":
                final_hashes,
        },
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
    print("4. CROSS-OBSERVATIONS")
    print("=" * 120)

    print(
        json.dumps(
            observations,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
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
    print("6. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06S2 real in-force metadata anatomy:",
        (
            "GREEN"
            if not failing
            else "RED"
        ),
    )

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Contract defined:",
        False,
    )

    print(
        "Production code modified:",
        False,
    )

    print(
        "Network used:",
        True,
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return (
        0
        if not failing
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
