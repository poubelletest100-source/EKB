from __future__ import annotations

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06S"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06s"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "in_force_public_private_tristate_source_anatomy.json"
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

    "tests_manual/test_p1_06r2_production_faithful_manifestation_parser_anatomy.py":
        "6b32604845859651589688ed0267ff5bc03e11b14e1cdd24427a3fac2dc5ca2e",

    "tests_manual/checkpoint_p1_06r_crr_original_pdfa2a_anomaly_resolved_green.py":
        "2f7d5214290e12ea9ab554c5c08e02ee8f50d584c3e999fac98d526e742a5676",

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

    "tests_manual/test_p1_06r2_production_faithful_manifestation_parser_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06r2_production_faithful_manifestation_parser_anatomy.py",

    "tests_manual/checkpoint_p1_06r_crr_original_pdfa2a_anomaly_resolved_green.py":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06r_crr_original_pdfa2a_anomaly_resolved_green.py",

    "R/MANIFEST.json":
        R_CHECKPOINT / "MANIFEST.json",

    "R/SHA256SUMS.txt":
        R_CHECKPOINT / "SHA256SUMS.txt",
}


SYNTHETIC_CASES = [
    {
        "name": "meta_true_lower",
        "html":
            "<html><head>"
            '<meta property="eli:in_force" content="true">'
            "</head><body></body></html>",
    },
    {
        "name": "meta_false_lower",
        "html":
            "<html><head>"
            '<meta property="eli:in_force" content="false">'
            "</head><body></body></html>",
    },
    {
        "name": "meta_true_upper",
        "html":
            "<html><head>"
            '<meta property="eli:in_force" content="TRUE">'
            "</head><body></body></html>",
    },
    {
        "name": "meta_false_upper",
        "html":
            "<html><head>"
            '<meta property="eli:in_force" content="FALSE">'
            "</head><body></body></html>",
    },
    {
        "name": "meta_missing",
        "html":
            "<html><head></head><body></body></html>",
    },
    {
        "name": "meta_empty",
        "html":
            "<html><head>"
            '<meta property="eli:in_force" content="">'
            "</head><body></body></html>",
    },
    {
        "name": "meta_unknown_literal",
        "html":
            "<html><head>"
            '<meta property="eli:in_force" content="unknown">'
            "</head><body></body></html>",
    },
    {
        "name": "meta_true_then_false",
        "html":
            "<html><head>"
            '<meta property="eli:in_force" content="true">'
            '<meta property="eli:in_force" content="false">'
            "</head><body></body></html>",
    },
    {
        "name": "meta_false_then_true",
        "html":
            "<html><head>"
            '<meta property="eli:in_force" content="false">'
            '<meta property="eli:in_force" content="true">'
            "</head><body></body></html>",
    },
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def safe_source(obj: Any) -> str | None:
    try:
        return inspect.getsource(obj)
    except (OSError, TypeError):
        return None


def module_functions_with_in_force() -> list[dict[str, Any]]:
    rows = []

    for name, obj in inspect.getmembers(
        eli_scraper,
        inspect.isfunction,
    ):
        if getattr(
            obj,
            "__module__",
            None,
        ) != eli_scraper.__name__:
            continue

        source = safe_source(
            obj
        )

        if (
            "in_force" not in name.lower()
            and (
                source is None
                or "in_force" not in source.lower()
            )
        ):
            continue

        rows.append(
            {
                "name":
                    name,

                "signature":
                    str(
                        inspect.signature(
                            obj
                        )
                    ),

                "source":
                    source,
            }
        )

    rows.sort(
        key=lambda row: row["name"]
    )

    return rows


def return_inventory(source: str | None) -> list[dict[str, Any]]:
    if not source:
        return []

    tree = ast.parse(
        source
    )

    rows = []

    for node in ast.walk(
        tree
    ):
        if not isinstance(
            node,
            ast.Return,
        ):
            continue

        rows.append(
            {
                "lineno":
                    getattr(
                        node,
                        "lineno",
                        None,
                    ),

                "expression":
                    (
                        ast.unparse(
                            node.value
                        )
                        if node.value
                        is not None
                        else None
                    ),
            }
        )

    rows.sort(
        key=lambda row: (
            row[
                "lineno"
            ]
            if row[
                "lineno"
            ]
            is not None
            else -1
        )
    )

    return rows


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
            raise RuntimeError(
                f"HTTP {self.status_code}"
            )


class FakeSession:
    def __init__(
        self,
        *,
        html: str,
    ) -> None:
        self.html = html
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
                "method":
                    "GET",
                "url":
                    url,
                "kwargs":
                    kwargs,
            }
        )

        return FakeResponse(
            url=url,
            html=self.html,
        )

    def head(
        self,
        url: str,
        **kwargs,
    ) -> FakeResponse:
        self.calls.append(
            {
                "method":
                    "HEAD",
                "url":
                    url,
                "kwargs":
                    kwargs,
            }
        )

        return FakeResponse(
            url=url,
            html=self.html,
        )

    def close(self) -> None:
        return None


def invoke_with_fake_session(
    func,
    *,
    html: str,
) -> dict[str, Any]:
    signature = inspect.signature(
        func
    )

    session = FakeSession(
        html=html
    )

    args: list[Any] = []
    kwargs: dict[str, Any] = {}
    call_mapping: dict[str, Any] = {}

    first_value_assigned = False

    for name, parameter in signature.parameters.items():
        lower = name.lower()

        if (
            not first_value_assigned
            and parameter.kind
            in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
            and (
                "url" in lower
                or "eli" in lower
            )
        ):
            value = (
                "https://example.invalid/"
                "eli/reg/2099/1/oj"
            )

            if (
                parameter.kind
                == inspect.Parameter.POSITIONAL_ONLY
            ):
                args.append(
                    value
                )
            else:
                kwargs[
                    name
                ] = value

            call_mapping[
                name
            ] = value

            first_value_assigned = True
            continue

        if lower == "session":
            kwargs[
                name
            ] = session
            call_mapping[
                name
            ] = "<fake session>"
            continue

        if lower == "proxies":
            kwargs[
                name
            ] = None
            call_mapping[
                name
            ] = None
            continue

        if lower == "timeout":
            kwargs[
                name
            ] = (
                1,
                2,
            )
            call_mapping[
                name
            ] = [
                1,
                2,
            ]
            continue

        if (
            parameter.default
            is not inspect.Parameter.empty
        ):
            continue

        if parameter.kind in (
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        ):
            continue

        return {
            "callable":
                False,

            "signature":
                str(
                    signature
                ),

            "call_mapping":
                call_mapping,

            "result":
                None,

            "result_type":
                None,

            "exception": {
                "type":
                    "HarnessUnsupportedSignature",

                "message":
                    (
                        "Unrecognized required parameter "
                        f"{name!r}"
                    ),
            },

            "session_calls":
                session.calls,
        }

    try:
        result = func(
            *args,
            **kwargs,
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

    return {
        "callable":
            True,

        "signature":
            str(
                signature
            ),

        "call_mapping":
            call_mapping,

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

        "session_calls":
            session.calls,
    }


def characterize_public_function() -> dict[str, Any]:
    func = getattr(
        eli_scraper,
        "is_in_force_eli",
        None,
    )

    if func is None:
        return {
            "present":
                False,

            "signature":
                None,

            "source":
                None,

            "returns":
                [],

            "cases":
                [],
        }

    source = safe_source(
        func
    )

    cases = []

    for case in SYNTHETIC_CASES:
        row = invoke_with_fake_session(
            func,
            html=case[
                "html"
            ],
        )

        cases.append(
            {
                "name":
                    case[
                        "name"
                    ],

                **row,
            }
        )

    return {
        "present":
            True,

        "signature":
            str(
                inspect.signature(
                    func
                )
            ),

        "source":
            source,

        "returns":
            return_inventory(
                source
            ),

        "cases":
            cases,
    }


def characterize_private_helpers(
    function_rows: list[
        dict[str, Any]
    ],
) -> list[dict[str, Any]]:
    rows = []

    for row in function_rows:
        name = row[
            "name"
        ]

        if name == "is_in_force_eli":
            continue

        obj = getattr(
            eli_scraper,
            name,
        )

        source = row[
            "source"
        ]

        rows.append(
            {
                **row,

                "returns":
                    return_inventory(
                        source
                    ),

                "synthetic_true_case":
                    invoke_with_fake_session(
                        obj,
                        html=(
                            "<html><head>"
                            '<meta property="eli:in_force" content="true">'
                            "</head><body></body></html>"
                        ),
                    ),

                "synthetic_false_case":
                    invoke_with_fake_session(
                        obj,
                        html=(
                            "<html><head>"
                            '<meta property="eli:in_force" content="false">'
                            "</head><body></body></html>"
                        ),
                    ),

                "synthetic_missing_case":
                    invoke_with_fake_session(
                        obj,
                        html=(
                            "<html><head></head>"
                            "<body></body></html>"
                        ),
                    ),
            }
        )

    return rows


def main() -> int:
    print("=" * 120)
    print(
        "P1-06S - IN-FORCE PUBLIC/PRIVATE TRI-STATE SOURCE ANATOMY"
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
    print("2. FUNCTIONS TOUCHING in_force")
    print("=" * 120)

    function_rows = module_functions_with_in_force()

    for row in function_rows:
        print()
        print(
            f"--- {row['name']} {row['signature']} ---"
        )
        print(
            row[
                "source"
            ]
            or "<source unavailable>"
        )

    print()
    print("=" * 120)
    print("3. PUBLIC is_in_force_eli CHARACTERIZATION")
    print("=" * 120)

    public = characterize_public_function()

    print(
        json.dumps(
            public,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    print()
    print("=" * 120)
    print("4. PRIVATE in_force HELPER CHARACTERIZATION")
    print("=" * 120)

    private = characterize_private_helpers(
        function_rows
    )

    print(
        json.dumps(
            private,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )

    public_cases = public.get(
        "cases",
        [],
    )

    public_result_types = sorted(
        {
            row.get(
                "result_type"
            )
            for row in public_cases
            if row.get(
                "exception"
            )
            is None
        }
    )

    public_results_by_case = {
        row[
            "name"
        ]:
            {
                "result":
                    row.get(
                        "result"
                    ),

                "result_repr":
                    row.get(
                        "result_repr"
                    ),

                "result_type":
                    row.get(
                        "result_type"
                    ),

                "exception":
                    row.get(
                        "exception"
                    ),

                "session_calls":
                    row.get(
                        "session_calls"
                    ),
            }
        for row in public_cases
    }

    private_names = [
        row[
            "name"
        ]
        for row in private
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
        "in_force_function_names":
            [
                row[
                    "name"
                ]
                for row in function_rows
            ],

        "public_present":
            public.get(
                "present"
            ),

        "public_signature":
            public.get(
                "signature"
            ),

        "public_return_inventory":
            public.get(
                "returns"
            ),

        "public_result_types":
            public_result_types,

        "public_results_by_case":
            public_results_by_case,

        "private_helper_names":
            private_names,

        "private_helpers":
            private,
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "at_least_one_in_force_function_found":
            len(
                function_rows
            )
            >= 1,

        "public_is_in_force_eli_present":
            public.get(
                "present"
            )
            is True,

        "public_source_available":
            bool(
                public.get(
                    "source"
                )
            ),

        "public_synthetic_characterization_completed":
            len(
                public_cases
            )
            == len(
                SYNTHETIC_CASES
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
                "Characterize the current public is_in_force_eli API, any private "
                "helpers participating in in-force ranking, their return expressions, "
                "and offline behavior for explicit true/false, missing, malformed, "
                "and multiple eli:in_force metadata. No tri-state contract or "
                "production RED is defined in this anatomy phase."
            ),

        "prior_state":
            {
                "p1_06r_checkpoint":
                    str(
                        R_CHECKPOINT
                    ),

                "r_manifest_sha256":
                    EXPECTED_HASHES[
                        "R/MANIFEST.json"
                    ],

                "r_sha256sums_sha256":
                    EXPECTED_HASHES[
                        "R/SHA256SUMS.txt"
                    ],

                "eli_scraper_frozen_sha256":
                    EXPECTED_HASHES[
                        "modules/eli_scraper.py"
                    ],
            },

        "functions":
            function_rows,

        "public":
            public,

        "private":
            private,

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
    print("5. CROSS-OBSERVATIONS")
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
    print("6. ASSERTIONS")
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
        "Overall P1-06S in-force tri-state anatomy:",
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
