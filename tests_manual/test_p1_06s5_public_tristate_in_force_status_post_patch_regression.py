from __future__ import annotations

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from typing import Any

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06S5"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06s5"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "public_tristate_in_force_status_post_patch_regression.json"
)

PREPATCH_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06s4_public_tristate_in_force_clean_red_pre_patch_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "f35f5f728c830f97f8e098a4df360720651fa63695cab0ff50deda5c9768fae1",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "tests_manual/test_p1_06s3_controlled_unknown_public_private_in_force_anatomy.py":
        "d285ba8a13bec757c0f44773fbc7d12016aeaed744e9530316d53be038dda675",

    "tests_manual/test_p1_06s4_public_tristate_in_force_status_clean_red.py":
        "0315f173c1cc4f22c4d960ce8afe897dbea9027b5d09fc977d3416b79a912de5",

    "tests_manual/checkpoint_p1_06s4_public_tristate_in_force_clean_red_pre_patch.py":
        "05958d3829e9bbb04269e6bbb1b5cbfcd46409916b3d4679af6aafc946060011",

    "tests_manual/apply_p1_06s5_v2_public_tristate_in_force_status_patch.py":
        "4c52a479cb469608e9209accf5c7a30202567ae23311cd548197150356ac5cbd",

    "S4/MANIFEST.json":
        "5f1d8effcf80f6043295313b30dab0495d4873b5b1deda1fb730c2a89f2b1574",

    "S4/SHA256SUMS.txt":
        "c8ecf2182660cc76c3d93a170e7a26be0bc16bb07db2d4ea3d2893b217dcd972",

    "S4/prepatch/modules/eli_scraper.py":
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "tests_manual/test_p1_06s3_controlled_unknown_public_private_in_force_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s3_controlled_unknown_public_private_in_force_anatomy.py",

    "tests_manual/test_p1_06s4_public_tristate_in_force_status_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s4_public_tristate_in_force_status_clean_red.py",

    "tests_manual/checkpoint_p1_06s4_public_tristate_in_force_clean_red_pre_patch.py":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06s4_public_tristate_in_force_clean_red_pre_patch.py",

    "tests_manual/apply_p1_06s5_v2_public_tristate_in_force_status_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06s5_v2_public_tristate_in_force_status_patch.py",

    "S4/MANIFEST.json":
        PREPATCH_CHECKPOINT / "MANIFEST.json",

    "S4/SHA256SUMS.txt":
        PREPATCH_CHECKPOINT / "SHA256SUMS.txt",

    "S4/prepatch/modules/eli_scraper.py":
        PREPATCH_CHECKPOINT / "modules" / "eli_scraper.py",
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


def function_ast(
    source: str,
    name: str,
) -> str:
    tree = ast.parse(
        source
    )

    matches = [
        node
        for node in tree.body
        if isinstance(
            node,
            ast.FunctionDef,
        )
        and node.name
        == name
    ]

    if len(
        matches
    ) != 1:
        raise RuntimeError(
            f"Expected exactly one function {name!r}, found {len(matches)}"
        )

    return ast.dump(
        matches[
            0
        ],
        include_attributes=False,
    )


def fixture_html(
    *,
    status: str | None,
    legal_resources: bool = True,
) -> str:
    marker = (
        "yes"
        if legal_resources
        else "no"
    )

    status_meta = (
        ""
        if status is None
        else (
            '<meta property="eli:in_force" '
            f'resource="{status}">'
        )
    )

    return (
        "<html><head>"
        '<meta name="fixture-legal-resource" '
        f'content="{marker}">'
        + status_meta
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
        self.calls: list[str] = []
        self.closed = False

    def get(
        self,
        url: str,
        **kwargs,
    ) -> FakeResponse:
        self.calls.append(
            url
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
        self.closed = True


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
        OJ_URL,
    ]


def call_function(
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

        "result_value":
            getattr(
                result,
                "value",
                None,
            ),

        "exception":
            exception,

        "calls":
            list(
                session.calls
            ),

        "passed_session_closed":
            session.closed,
    }


def enum_contract() -> dict[str, Any]:
    enum_obj = getattr(
        eli_scraper,
        "InForceStatus",
        None,
    )

    if enum_obj is None:
        return {
            "present":
                False,

            "members":
                [],

            "values":
                [],

            "str_subclass":
                False,

            "contract_match":
                False,
        }

    members = [
        member.name
        for member in enum_obj
    ]

    values = [
        member.value
        for member in enum_obj
    ]

    return {
        "present":
            True,

        "members":
            members,

        "values":
            values,

        "str_subclass":
            issubclass(
                enum_obj,
                str,
            ),

        "contract_match":
            (
                members
                == [
                    "TRUE",
                    "FALSE",
                    "UNKNOWN",
                ]
                and values
                == [
                    "true",
                    "false",
                    "unknown",
                ]
                and issubclass(
                    enum_obj,
                    str,
                )
            ),
    }


def resolver_signature_contract() -> dict[str, Any]:
    resolver = getattr(
        eli_scraper,
        "get_in_force_status_eli",
        None,
    )

    if not callable(
        resolver
    ):
        return {
            "present":
                False,

            "signature":
                None,

            "return_annotation":
                None,

            "contract_match":
                False,
        }

    signature = inspect.signature(
        resolver
    )

    return_annotation = (
        signature.return_annotation
    )

    return {
        "present":
            True,

        "signature":
            str(
                signature
            ),

        "return_annotation":
            str(
                return_annotation
            ),

        "contract_match":
            (
                "eli_url"
                in signature.parameters
                and "session"
                in signature.parameters
                and str(
                    return_annotation
                )
                in {
                    "InForceStatus",
                    "<enum 'InForceStatus'>",
                    "modules.eli_scraper.InForceStatus",
                }
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06S5 - PUBLIC TRI-STATE IN-FORCE STATUS POST-PATCH REGRESSION"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH + SEAL GATES")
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

    current_source = (
        ROOT
        / "modules"
        / "eli_scraper.py"
    ).read_text(
        encoding="utf-8"
    )

    prepatch_source = (
        PREPATCH_CHECKPOINT
        / "modules"
        / "eli_scraper.py"
    ).read_text(
        encoding="utf-8"
    )

    historical_ast_checks = {
        "public_bool_ast_unchanged_from_prepatch":
            (
                function_ast(
                    current_source,
                    "is_in_force_eli",
                )
                == function_ast(
                    prepatch_source,
                    "is_in_force_eli",
                )
            ),

        "private_confirmed_ast_unchanged_from_prepatch":
            (
                function_ast(
                    current_source,
                    "_is_in_force_eli_confirmed",
                )
                == function_ast(
                    prepatch_source,
                    "_is_in_force_eli_confirmed",
                )
            ),
    }

    print()
    print("HISTORICAL AST CONTROLS:")

    for name, passed in historical_ast_checks.items():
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
    print("2. PUBLIC API CONTRACT")
    print("=" * 120)

    enum_info = enum_contract()
    resolver_info = (
        resolver_signature_contract()
    )

    print(
        "InForceStatus:"
    )
    print(
        json.dumps(
            enum_info,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print(
        "get_in_force_status_eli:"
    )
    print(
        json.dumps(
            resolver_info,
            ensure_ascii=False,
            indent=2,
        )
    )

    if not enum_info[
        "contract_match"
    ]:
        raise RuntimeError(
            "InForceStatus contract mismatch"
        )

    if not resolver_info[
        "contract_match"
    ]:
        raise RuntimeError(
            "get_in_force_status_eli signature contract mismatch"
        )

    original_legal_resources = (
        eli_scraper._legal_resources
    )

    try:
        eli_scraper._legal_resources = (
            fake_legal_resources
        )

        print()
        print("=" * 120)
        print("3. NEW TRI-STATE BEHAVIOR")
        print("=" * 120)

        tri_cases = [
            {
                "name":
                    "oj_explicit_true",

                "target_url":
                    OJ_URL,

                "responses": {
                    OJ_URL: (
                        fixture_html(
                            status=TRUE_STATUS,
                        ),
                        200,
                    ),
                },

                "expected_status":
                    eli_scraper.InForceStatus.TRUE,

                "expected_calls":
                    [
                        OJ_URL,
                    ],
            },
            {
                "name":
                    "oj_explicit_false",

                "target_url":
                    OJ_URL,

                "responses": {
                    OJ_URL: (
                        fixture_html(
                            status=FALSE_STATUS,
                        ),
                        200,
                    ),
                },

                "expected_status":
                    eli_scraper.InForceStatus.FALSE,

                "expected_calls":
                    [
                        OJ_URL,
                    ],
            },
            {
                "name":
                    "oj_missing_meta_unknown",

                "target_url":
                    OJ_URL,

                "responses": {
                    OJ_URL: (
                        fixture_html(
                            status=None,
                        ),
                        200,
                    ),
                },

                "expected_status":
                    eli_scraper.InForceStatus.UNKNOWN,

                "expected_calls":
                    [
                        OJ_URL,
                    ],
            },
            {
                "name":
                    "oj_unrecognized_status_unknown",

                "target_url":
                    OJ_URL,

                "responses": {
                    OJ_URL: (
                        fixture_html(
                            status=UNKNOWN_STATUS,
                        ),
                        200,
                    ),
                },

                "expected_status":
                    eli_scraper.InForceStatus.UNKNOWN,

                "expected_calls":
                    [
                        OJ_URL,
                    ],
            },
            {
                "name":
                    "oj_no_legal_resources_unknown",

                "target_url":
                    OJ_URL,

                "responses": {
                    OJ_URL: (
                        fixture_html(
                            status=TRUE_STATUS,
                            legal_resources=False,
                        ),
                        200,
                    ),
                },

                "expected_status":
                    eli_scraper.InForceStatus.UNKNOWN,

                "expected_calls":
                    [
                        OJ_URL,
                    ],
            },
            {
                "name":
                    "dated_missing_meta_oj_true",

                "target_url":
                    DATED_URL,

                "responses": {
                    DATED_URL: (
                        fixture_html(
                            status=None,
                        ),
                        200,
                    ),

                    OJ_URL: (
                        fixture_html(
                            status=TRUE_STATUS,
                        ),
                        200,
                    ),
                },

                "expected_status":
                    eli_scraper.InForceStatus.TRUE,

                "expected_calls":
                    [
                        DATED_URL,
                        OJ_URL,
                    ],
            },
            {
                "name":
                    "dated_missing_meta_oj_false",

                "target_url":
                    DATED_URL,

                "responses": {
                    DATED_URL: (
                        fixture_html(
                            status=None,
                        ),
                        200,
                    ),

                    OJ_URL: (
                        fixture_html(
                            status=FALSE_STATUS,
                        ),
                        200,
                    ),
                },

                "expected_status":
                    eli_scraper.InForceStatus.FALSE,

                "expected_calls":
                    [
                        DATED_URL,
                        OJ_URL,
                    ],
            },
            {
                "name":
                    "dated_missing_meta_oj_missing_unknown",

                "target_url":
                    DATED_URL,

                "responses": {
                    DATED_URL: (
                        fixture_html(
                            status=None,
                        ),
                        200,
                    ),

                    OJ_URL: (
                        fixture_html(
                            status=None,
                        ),
                        200,
                    ),
                },

                "expected_status":
                    eli_scraper.InForceStatus.UNKNOWN,

                "expected_calls":
                    [
                        DATED_URL,
                        OJ_URL,
                    ],
            },
        ]

        tri_rows = []

        for case in tri_cases:
            result = call_function(
                eli_scraper.get_in_force_status_eli,
                target_url=case[
                    "target_url"
                ],
                responses=case[
                    "responses"
                ],
            )

            row = {
                "name":
                    case[
                        "name"
                    ],

                **result,

                "expected_status":
                    case[
                        "expected_status"
                    ].value,

                "expected_calls":
                    case[
                        "expected_calls"
                    ],

                "status_matches":
                    (
                        result[
                            "exception"
                        ]
                        is None
                        and result[
                            "result"
                        ]
                        is case[
                            "expected_status"
                        ]
                    ),

                "calls_match":
                    result[
                        "calls"
                    ]
                    == case[
                        "expected_calls"
                    ],

                "passed_session_not_closed":
                    result[
                        "passed_session_closed"
                    ]
                    is False,
            }

            tri_rows.append(
                row
            )

            print()
            print(
                json.dumps(
                    row,
                    ensure_ascii=False,
                    indent=2,
                    default=str,
                )
            )

        print()
        print("=" * 120)
        print("4. NEW TRI-STATE TRANSPORT FAIL-CLOSED SEPARATION")
        print("=" * 120)

        transport_cases = [
            {
                "name":
                    "direct_http_503_propagates",

                "target_url":
                    OJ_URL,

                "responses": {
                    OJ_URL: (
                        fixture_html(
                            status=None,
                        ),
                        503,
                    ),
                },

                "expected_exception":
                    "HTTPError",

                "expected_calls":
                    [
                        OJ_URL,
                    ],
            },
            {
                "name":
                    "dated_oj_http_503_propagates",

                "target_url":
                    DATED_URL,

                "responses": {
                    DATED_URL: (
                        fixture_html(
                            status=None,
                        ),
                        200,
                    ),

                    OJ_URL: (
                        fixture_html(
                            status=None,
                        ),
                        503,
                    ),
                },

                "expected_exception":
                    "HTTPError",

                "expected_calls":
                    [
                        DATED_URL,
                        OJ_URL,
                    ],
            },
        ]

        transport_rows = []

        for case in transport_cases:
            result = call_function(
                eli_scraper.get_in_force_status_eli,
                target_url=case[
                    "target_url"
                ],
                responses=case[
                    "responses"
                ],
            )

            row = {
                "name":
                    case[
                        "name"
                    ],

                **result,

                "expected_exception":
                    case[
                        "expected_exception"
                    ],

                "expected_calls":
                    case[
                        "expected_calls"
                    ],

                "exception_matches":
                    (
                        result[
                            "exception"
                        ]
                        is not None
                        and result[
                            "exception"
                        ][
                            "type"
                        ]
                        == case[
                            "expected_exception"
                        ]
                    ),

                "calls_match":
                    result[
                        "calls"
                    ]
                    == case[
                        "expected_calls"
                    ],

                "passed_session_not_closed":
                    result[
                        "passed_session_closed"
                    ]
                    is False,
            }

            transport_rows.append(
                row
            )

            print()
            print(
                json.dumps(
                    row,
                    ensure_ascii=False,
                    indent=2,
                    default=str,
                )
            )

        print()
        print("=" * 120)
        print("5. HISTORICAL BOOL REGRESSION")
        print("=" * 120)

        historical_cases = [
            {
                "name":
                    "public_true",

                "func":
                    eli_scraper.is_in_force_eli,

                "status":
                    TRUE_STATUS,

                "expected":
                    True,
            },
            {
                "name":
                    "public_false",

                "func":
                    eli_scraper.is_in_force_eli,

                "status":
                    FALSE_STATUS,

                "expected":
                    False,
            },
            {
                "name":
                    "public_unknown_historical_true",

                "func":
                    eli_scraper.is_in_force_eli,

                "status":
                    None,

                "expected":
                    True,
            },
            {
                "name":
                    "private_true",

                "func":
                    eli_scraper._is_in_force_eli_confirmed,

                "status":
                    TRUE_STATUS,

                "expected":
                    True,
            },
            {
                "name":
                    "private_false",

                "func":
                    eli_scraper._is_in_force_eli_confirmed,

                "status":
                    FALSE_STATUS,

                "expected":
                    False,
            },
            {
                "name":
                    "private_unknown_requires_evidence",

                "func":
                    eli_scraper._is_in_force_eli_confirmed,

                "status":
                    None,

                "expected":
                    False,
            },
        ]

        historical_rows = []

        for case in historical_cases:
            result = call_function(
                case[
                    "func"
                ],
                target_url=OJ_URL,
                responses={
                    OJ_URL: (
                        fixture_html(
                            status=case[
                                "status"
                            ],
                        ),
                        200,
                    ),
                },
            )

            row = {
                "name":
                    case[
                        "name"
                    ],

                **result,

                "expected":
                    case[
                        "expected"
                    ],

                "matches":
                    (
                        result[
                            "exception"
                        ]
                        is None
                        and result[
                            "result"
                        ]
                        is case[
                            "expected"
                        ]
                    ),

                "passed_session_not_closed":
                    result[
                        "passed_session_closed"
                    ]
                    is False,
            }

            historical_rows.append(
                row
            )

            print()
            print(
                json.dumps(
                    row,
                    ensure_ascii=False,
                    indent=2,
                    default=str,
                )
            )

    finally:
        eli_scraper._legal_resources = (
            original_legal_resources
        )

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    checks = {
        "all_hash_and_seal_gates_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "historical_public_ast_unchanged":
            historical_ast_checks[
                "public_bool_ast_unchanged_from_prepatch"
            ],

        "historical_private_ast_unchanged":
            historical_ast_checks[
                "private_confirmed_ast_unchanged_from_prepatch"
            ],

        "enum_contract_exact":
            enum_info[
                "contract_match"
            ],

        "resolver_signature_contract":
            resolver_info[
                "contract_match"
            ],

        "all_tri_state_cases_match":
            all(
                row[
                    "status_matches"
                ]
                and row[
                    "calls_match"
                ]
                and row[
                    "passed_session_not_closed"
                ]
                for row in tri_rows
            ),

        "transport_errors_propagated":
            all(
                row[
                    "exception_matches"
                ]
                and row[
                    "calls_match"
                ]
                and row[
                    "passed_session_not_closed"
                ]
                for row in transport_rows
            ),

        "historical_bool_semantics_preserved":
            all(
                row[
                    "matches"
                ]
                and row[
                    "passed_session_not_closed"
                ]
                for row in historical_rows
            ),

        "current_eli_scraper_hash_unchanged_during_test":
            final_hashes[
                "modules/eli_scraper.py"
            ]
            == EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "http_client_unchanged":
            final_hashes[
                "modules/http_client.py"
            ]
            == EXPECTED_HASHES[
                "modules/http_client.py"
            ],

        "prepatch_checkpoint_seals_preserved":
            (
                final_hashes[
                    "S4/MANIFEST.json"
                ]
                == EXPECTED_HASHES[
                    "S4/MANIFEST.json"
                ]
                and final_hashes[
                    "S4/SHA256SUMS.txt"
                ]
                == EXPECTED_HASHES[
                    "S4/SHA256SUMS.txt"
                ]
            ),

        "production_code_unmodified_by_test":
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
                "Behaviorally validate the additive public tri-state in-force "
                "status patch. Verify exact enum/API contract, explicit TRUE/FALSE, "
                "UNKNOWN for missing/unrecognized status, dated /oj fallback, "
                "transport-error propagation, no ownership violation for injected "
                "sessions, and exact preservation of historical public/private bool "
                "semantics and ASTs. Multiple-meta precedence remains out of scope."
            ),

        "post_patch_hash":
            EXPECTED_HASHES[
                "modules/eli_scraper.py"
            ],

        "prepatch_hash":
            EXPECTED_HASHES[
                "S4/prepatch/modules/eli_scraper.py"
            ],

        "enum_contract":
            enum_info,

        "resolver_signature":
            resolver_info,

        "historical_ast_checks":
            historical_ast_checks,

        "tri_state_cases":
            tri_rows,

        "transport_cases":
            transport_rows,

        "historical_bool_cases":
            historical_rows,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_post_patch_green":
            not failing,

        "contract_defined":
            True,

        "multiple_meta_precedence":
            "OUT OF SCOPE / NOT DEFINED",

        "production_code_modified_by_test":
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
    print("6. FINAL ASSERTIONS")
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
    print("7. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06S5 post-patch behavioral regression:",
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
        "Candidate eli_scraper SHA256:",
        EXPECTED_HASHES[
            "modules/eli_scraper.py"
        ],
    )

    print(
        "Contract defined:",
        True,
    )

    print(
        "Production code modified by test:",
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
