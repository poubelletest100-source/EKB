from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06S3"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06s3"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "controlled_unknown_public_private_in_force_anatomy.json"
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

    "tests_manual/test_p1_06s2_real_in_force_metadata_public_private_anatomy.py":
        "b7c45260dcfbdd28776cd46f40efb9a012c74b283ae14954ed5dd77f774951c3",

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

    "tests_manual/test_p1_06s2_real_in_force_metadata_public_private_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s2_real_in_force_metadata_public_private_anatomy.py",

    "R/MANIFEST.json":
        R_CHECKPOINT / "MANIFEST.json",

    "R/SHA256SUMS.txt":
        R_CHECKPOINT / "SHA256SUMS.txt",
}


TRUE_STATUS = (
    "http://data.europa.eu/eli/ontology#InForce-inForce"
)

FALSE_STATUS = (
    "http://data.europa.eu/eli/ontology#InForce-notInForce"
)

UNKNOWN_STATUS = (
    "http://example.invalid/status/unknown"
)

OJ_URL = (
    "https://example.invalid/eli/reg/2099/1/oj"
)

DATED_URL = (
    "https://example.invalid/eli/reg/2099/1/2099-01-01"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def meta_html(
    values: list[str],
    *,
    legal_marker: bool = True,
) -> str:
    metas = "".join(
        (
            '<meta property="eli:in_force" '
            f'resource="{value}">'
        )
        for value in values
    )

    marker = (
        '<meta name="fixture-legal-resource" content="yes">'
        if legal_marker
        else
        '<meta name="fixture-legal-resource" content="no">'
    )

    return (
        "<html><head>"
        + marker
        + metas
        + "</head><body></body></html>"
    )


class FakeResponse:
    def __init__(
        self,
        *,
        url: str,
        html: str,
        status_code: int = 200,
    ) -> None:
        self.url = url
        self.status_code = status_code
        self.text = html
        self.content = html.encode(
            "utf-8"
        )
        self.headers = {
            "Content-Type":
                "text/html; charset=UTF-8",
        }

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            response = requests.Response()
            response.status_code = self.status_code
            response.url = self.url

            raise requests.HTTPError(
                f"{self.status_code} synthetic error",
                response=response,
            )


class FakeSession:
    def __init__(
        self,
        responses: dict[
            str,
            tuple[
                str,
                int,
            ],
        ],
    ) -> None:
        self.responses = responses
        self.calls: list[
            dict[str, Any]
        ] = []

    def get(
        self,
        url: str,
        **kwargs,
    ) -> FakeResponse:
        self.calls.append(
            {
                "url":
                    url,

                "kwargs":
                    kwargs,
            }
        )

        if url not in self.responses:
            raise AssertionError(
                f"Unexpected URL: {url}"
            )

        html, status_code = self.responses[
            url
        ]

        return FakeResponse(
            url=url,
            html=html,
            status_code=status_code,
        )

    def close(self) -> None:
        return None


CASES = [
    {
        "name":
            "oj_explicit_true",

        "target_url":
            OJ_URL,

        "responses": {
            OJ_URL: (
                meta_html(
                    [
                        TRUE_STATUS,
                    ]
                ),
                200,
            ),
        },

        "expected_public":
            True,

        "expected_private":
            True,
    },
    {
        "name":
            "oj_explicit_false",

        "target_url":
            OJ_URL,

        "responses": {
            OJ_URL: (
                meta_html(
                    [
                        FALSE_STATUS,
                    ]
                ),
                200,
            ),
        },

        "expected_public":
            False,

        "expected_private":
            False,
    },
    {
        "name":
            "oj_unknown_missing_meta",

        "target_url":
            OJ_URL,

        "responses": {
            OJ_URL: (
                meta_html(
                    []
                ),
                200,
            ),
        },

        "expected_public":
            True,

        "expected_private":
            False,
    },
    {
        "name":
            "oj_unknown_unrecognized_status",

        "target_url":
            OJ_URL,

        "responses": {
            OJ_URL: (
                meta_html(
                    [
                        UNKNOWN_STATUS,
                    ]
                ),
                200,
            ),
        },

        "expected_public":
            False,

        "expected_private":
            False,
    },
    {
        "name":
            "oj_multiple_true_then_false",

        "target_url":
            OJ_URL,

        "responses": {
            OJ_URL: (
                meta_html(
                    [
                        TRUE_STATUS,
                        FALSE_STATUS,
                    ]
                ),
                200,
            ),
        },

        "expected_public":
            True,

        "expected_private":
            True,
    },
    {
        "name":
            "oj_multiple_false_then_true",

        "target_url":
            OJ_URL,

        "responses": {
            OJ_URL: (
                meta_html(
                    [
                        FALSE_STATUS,
                        TRUE_STATUS,
                    ]
                ),
                200,
            ),
        },

        "expected_public":
            False,

        "expected_private":
            False,
    },
    {
        "name":
            "dated_explicit_true",

        "target_url":
            DATED_URL,

        "responses": {
            DATED_URL: (
                meta_html(
                    [
                        TRUE_STATUS,
                    ]
                ),
                200,
            ),
        },

        "expected_public":
            True,

        "expected_private":
            True,
    },
    {
        "name":
            "dated_explicit_false",

        "target_url":
            DATED_URL,

        "responses": {
            DATED_URL: (
                meta_html(
                    [
                        FALSE_STATUS,
                    ]
                ),
                200,
            ),
        },

        "expected_public":
            False,

        "expected_private":
            False,
    },
    {
        "name":
            "dated_missing_meta_oj_true",

        "target_url":
            DATED_URL,

        "responses": {
            DATED_URL: (
                meta_html(
                    []
                ),
                200,
            ),

            OJ_URL: (
                meta_html(
                    [
                        TRUE_STATUS,
                    ]
                ),
                200,
            ),
        },

        "expected_public":
            True,

        "expected_private":
            True,
    },
    {
        "name":
            "dated_missing_meta_oj_false",

        "target_url":
            DATED_URL,

        "responses": {
            DATED_URL: (
                meta_html(
                    []
                ),
                200,
            ),

            OJ_URL: (
                meta_html(
                    [
                        FALSE_STATUS,
                    ]
                ),
                200,
            ),
        },

        "expected_public":
            False,

        "expected_private":
            False,
    },
    {
        "name":
            "dated_missing_meta_oj_missing_meta",

        "target_url":
            DATED_URL,

        "responses": {
            DATED_URL: (
                meta_html(
                    []
                ),
                200,
            ),

            OJ_URL: (
                meta_html(
                    []
                ),
                200,
            ),
        },

        "expected_public":
            True,

        "expected_private":
            False,
    },
    {
        "name":
            "dated_missing_meta_oj_http_503",

        "target_url":
            DATED_URL,

        "responses": {
            DATED_URL: (
                meta_html(
                    []
                ),
                200,
            ),

            OJ_URL: (
                meta_html(
                    []
                ),
                503,
            ),
        },

        "expected_public":
            True,

        "expected_private_exception":
            "HTTPError",
    },
]


def fake_legal_resources(
    soup,
) -> list[str]:
    marker = soup.find(
        "meta",
        attrs={
            "name":
                "fixture-legal-resource",
        },
    )

    if (
        marker is None
        or marker.get(
            "content"
        )
        != "yes"
    ):
        return []

    return [
        "http://data.europa.eu/eli/reg/2099/1/oj",
    ]


def run_function(
    func,
    *,
    target_url: str,
    responses: dict[
        str,
        tuple[
            str,
            int,
        ],
    ],
) -> dict[str, Any]:
    session = FakeSession(
        responses=responses
    )

    try:
        try:
            result = func(
                target_url,
                proxies=None,
                timeout=(
                    1,
                    2,
                ),
                session=session,
            )

            exception = None

        except Exception as exc:
            result = None

            exception = {
                "type":
                    type(
                        exc
                    ).__name__,

                "message":
                    str(
                        exc
                    ),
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

        "calls": [
            row[
                "url"
            ]
            for row
            in session.calls
        ],
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06S3 - CONTROLLED UNKNOWN PUBLIC/PRIVATE IN-FORCE ANATOMY"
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
            actual
            == expected
        )

        print(
            name,
            "=>",
            (
                "PASS"
                if passed
                else "FAIL"
            ),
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
    print("2. CONTROLLED FIXTURE CONTRACT")
    print("=" * 120)

    print(
        "TRUE_STATUS:",
        TRUE_STATUS,
    )

    print(
        "FALSE_STATUS:",
        FALSE_STATUS,
    )

    print(
        "UNKNOWN_STATUS:",
        UNKNOWN_STATUS,
    )

    print(
        "OJ_URL:",
        OJ_URL,
    )

    print(
        "DATED_URL:",
        DATED_URL,
    )

    print(
        "_resource_expression_date(OJ_URL):",
        eli_scraper._resource_expression_date(
            OJ_URL
        ),
    )

    print(
        "_resource_expression_date(DATED_URL):",
        eli_scraper._resource_expression_date(
            DATED_URL
        ),
    )

    original_legal_resources = (
        eli_scraper._legal_resources
    )

    case_rows = []

    try:
        eli_scraper._legal_resources = (
            fake_legal_resources
        )

        print()
        print("=" * 120)
        print("3. PUBLIC vs PRIVATE CONTROLLED CASES")
        print("=" * 120)

        for case in CASES:
            public = run_function(
                eli_scraper.is_in_force_eli,
                target_url=case[
                    "target_url"
                ],
                responses=case[
                    "responses"
                ],
            )

            private = run_function(
                eli_scraper._is_in_force_eli_confirmed,
                target_url=case[
                    "target_url"
                ],
                responses=case[
                    "responses"
                ],
            )

            public_expected = case.get(
                "expected_public"
            )

            private_expected = case.get(
                "expected_private"
            )

            private_exception_expected = (
                case.get(
                    "expected_private_exception"
                )
            )

            public_match = (
                public[
                    "exception"
                ]
                is None
                and public[
                    "result"
                ]
                == public_expected
            )

            if (
                private_exception_expected
                is not None
            ):
                private_match = (
                    private[
                        "exception"
                    ]
                    is not None
                    and private[
                        "exception"
                    ][
                        "type"
                    ]
                    == private_exception_expected
                )

            else:
                private_match = (
                    private[
                        "exception"
                    ]
                    is None
                    and private[
                        "result"
                    ]
                    == private_expected
                )

            row = {
                "name":
                    case[
                        "name"
                    ],

                "target_url":
                    case[
                        "target_url"
                    ],

                "public":
                    public,

                "private_confirmed":
                    private,

                "expected_public":
                    public_expected,

                "expected_private":
                    private_expected,

                "expected_private_exception":
                    private_exception_expected,

                "public_matches_expected":
                    public_match,

                "private_matches_expected":
                    private_match,

                "public_private_same_value":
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

            case_rows.append(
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

    finally:
        eli_scraper._legal_resources = (
            original_legal_resources
        )

    by_name = {
        row[
            "name"
        ]:
            row
        for row
        in case_rows
    }

    divergence_names = [
        row[
            "name"
        ]
        for row
        in case_rows
        if not row[
            "public_private_same_value"
        ]
    ]

    public_unknown_rows = [
        "oj_unknown_missing_meta",
        "dated_missing_meta_oj_missing_meta",
        "dated_missing_meta_oj_http_503",
    ]

    multiple_rows = [
        "oj_multiple_true_then_false",
        "oj_multiple_false_then_true",
    ]

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    observations = {
        "case_count":
            len(
                case_rows
            ),

        "all_public_expectations_met":
            all(
                row[
                    "public_matches_expected"
                ]
                for row
                in case_rows
            ),

        "all_private_expectations_met":
            all(
                row[
                    "private_matches_expected"
                ]
                for row
                in case_rows
            ),

        "public_private_divergence_cases":
            divergence_names,

        "public_unknown_cases": {
            name: {
                "public":
                    by_name[
                        name
                    ][
                        "public"
                    ],

                "private_confirmed":
                    by_name[
                        name
                    ][
                        "private_confirmed"
                    ],
            }
            for name
            in public_unknown_rows
        },

        "multiple_meta_cases": {
            name: {
                "public_result":
                    by_name[
                        name
                    ][
                        "public"
                    ][
                        "result"
                    ],

                "private_result":
                    by_name[
                        name
                    ][
                        "private_confirmed"
                    ][
                        "result"
                    ],
            }
            for name
            in multiple_rows
        },

        "source_semantic_summary": {
            "public_missing_status_fallback":
                True,

            "private_confirmed_missing_status_fallback":
                False,

            "multiple_meta_observed_policy":
                (
                    "first matching eli:in_force meta wins "
                    "because BeautifulSoup.find() is used"
                ),
        },
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "dated_url_recognized_as_dated":
            (
                eli_scraper._resource_expression_date(
                    DATED_URL
                )
                is not None
            ),

        "oj_url_recognized_as_undated":
            (
                eli_scraper._resource_expression_date(
                    OJ_URL
                )
                is None
            ),

        "all_controlled_cases_executed":
            len(
                case_rows
            )
            == len(
                CASES
            ),

        "all_public_expectations_met":
            observations[
                "all_public_expectations_met"
            ],

        "all_private_expectations_met":
            observations[
                "all_private_expectations_met"
            ],

        "undated_unknown_public_true_private_false":
            (
                by_name[
                    "oj_unknown_missing_meta"
                ][
                    "public"
                ][
                    "result"
                ]
                is True
                and by_name[
                    "oj_unknown_missing_meta"
                ][
                    "private_confirmed"
                ][
                    "result"
                ]
                is False
            ),

        "dated_unknown_after_oj_unknown_public_true_private_false":
            (
                by_name[
                    "dated_missing_meta_oj_missing_meta"
                ][
                    "public"
                ][
                    "result"
                ]
                is True
                and by_name[
                    "dated_missing_meta_oj_missing_meta"
                ][
                    "private_confirmed"
                ][
                    "result"
                ]
                is False
            ),

        "multiple_meta_first_match_semantics_characterized":
            (
                by_name[
                    "oj_multiple_true_then_false"
                ][
                    "public"
                ][
                    "result"
                ]
                is True
                and by_name[
                    "oj_multiple_false_then_true"
                ][
                    "public"
                ][
                    "result"
                ]
                is False
            ),

        "frozen_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_not_used":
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
                "Characterize the actual UNKNOWN semantics without the invalid "
                "fixtures from P1-06S. Use the real ELI status URI values observed "
                "by S2, force the legal-resource precondition to be valid, and "
                "exercise public is_in_force_eli() versus private "
                "_is_in_force_eli_confirmed() across explicit TRUE, explicit FALSE, "
                "missing status, unrecognized status, dated /oj fallback, HTTP "
                "failure, and multiple eli:in_force metadata. Anatomy only: no "
                "tri-state API contract and no product RED are defined yet."
            ),

        "fixture_contract": {
            "true_status":
                TRUE_STATUS,

            "false_status":
                FALSE_STATUS,

            "unknown_status":
                UNKNOWN_STATUS,

            "legal_resources_monkeypatch":
                (
                    "Only bypasses the unrelated _legal_resources prerequisite. "
                    "Status parsing, dated/undated detection, /oj construction, "
                    "HTTP exception handling, and public/private return logic are "
                    "the unmodified production implementations."
                ),
        },

        "cases":
            case_rows,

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
            False,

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
        "Overall P1-06S3 controlled UNKNOWN anatomy:",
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
        False,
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
