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


PHASE = "P1-06S4"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06s4"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "public_tristate_in_force_status_clean_red.json"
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

    "tests_manual/test_p1_06s3_controlled_unknown_public_private_in_force_anatomy.py":
        "d285ba8a13bec757c0f44773fbc7d12016aeaed744e9530316d53be038dda675",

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

    "tests_manual/test_p1_06s3_controlled_unknown_public_private_in_force_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06s3_controlled_unknown_public_private_in_force_anatomy.py",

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

OJ_URL = (
    "https://example.invalid/eli/reg/2099/1/oj"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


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
                "url":
                    url,
                "kwargs":
                    kwargs,
            }
        )

        if url != OJ_URL:
            raise AssertionError(
                f"Unexpected URL: {url}"
            )

        return FakeResponse(
            url=url,
            html=self.html,
        )

    def close(self) -> None:
        return None


def status_html(
    status: str | None,
) -> str:
    if status is None:
        meta = ""
    else:
        meta = (
            '<meta property="eli:in_force" '
            f'resource="{status}">'
        )

    return (
        "<html><head>"
        '<meta name="fixture-legal-resource" content="yes">'
        + meta
        + "</head><body></body></html>"
    )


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


def invoke_existing(
    func,
    *,
    status: str | None,
) -> dict[str, Any]:
    session = FakeSession(
        html=status_html(
            status
        )
    )

    try:
        try:
            result = func(
                OJ_URL,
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

        "calls":
            [
                row[
                    "url"
                ]
                for row
                in session.calls
            ],
    }


def enum_contract_observation() -> dict[str, Any]:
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
                None,

            "values":
                None,

            "contract_match":
                False,
        }

    try:
        members = [
            member.name
            for member
            in enum_obj
        ]

        values = [
            member.value
            for member
            in enum_obj
        ]

    except Exception as exc:
        return {
            "present":
                True,

            "members":
                None,

            "values":
                None,

            "contract_match":
                False,

            "exception": {
                "type":
                    type(
                        exc
                    ).__name__,

                "message":
                    str(
                        exc
                    ),
            },
        }

    return {
        "present":
            True,

        "members":
            members,

        "values":
            values,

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
            ),
    }


def resolver_contract_observation() -> dict[str, Any]:
    resolver = getattr(
        eli_scraper,
        "get_in_force_status_eli",
        None,
    )

    return {
        "present":
            callable(
                resolver
            ),

        "name":
            getattr(
                resolver,
                "__name__",
                None,
            ),

        "contract_match":
            callable(
                resolver
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06S4 - PUBLIC TRI-STATE IN-FORCE STATUS CLEAN RED"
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
    print("2. EXISTING BOOL SEMANTICS CONTROLS")
    print("=" * 120)

    original_legal_resources = (
        eli_scraper._legal_resources
    )

    try:
        eli_scraper._legal_resources = (
            fake_legal_resources
        )

        controls = {
            "public_true":
                invoke_existing(
                    eli_scraper.is_in_force_eli,
                    status=TRUE_STATUS,
                ),

            "public_false":
                invoke_existing(
                    eli_scraper.is_in_force_eli,
                    status=FALSE_STATUS,
                ),

            "public_unknown":
                invoke_existing(
                    eli_scraper.is_in_force_eli,
                    status=None,
                ),

            "private_true":
                invoke_existing(
                    eli_scraper._is_in_force_eli_confirmed,
                    status=TRUE_STATUS,
                ),

            "private_false":
                invoke_existing(
                    eli_scraper._is_in_force_eli_confirmed,
                    status=FALSE_STATUS,
                ),

            "private_unknown":
                invoke_existing(
                    eli_scraper._is_in_force_eli_confirmed,
                    status=None,
                ),
        }

    finally:
        eli_scraper._legal_resources = (
            original_legal_resources
        )

    print(
        json.dumps(
            controls,
            ensure_ascii=False,
            indent=2,
        )
    )

    bool_controls = {
        "public_true_is_true":
            controls[
                "public_true"
            ][
                "result"
            ]
            is True
            and controls[
                "public_true"
            ][
                "exception"
            ]
            is None,

        "public_false_is_false":
            controls[
                "public_false"
            ][
                "result"
            ]
            is False
            and controls[
                "public_false"
            ][
                "exception"
            ]
            is None,

        "public_unknown_preserves_historical_true":
            controls[
                "public_unknown"
            ][
                "result"
            ]
            is True
            and controls[
                "public_unknown"
            ][
                "exception"
            ]
            is None,

        "private_true_is_true":
            controls[
                "private_true"
            ][
                "result"
            ]
            is True
            and controls[
                "private_true"
            ][
                "exception"
            ]
            is None,

        "private_false_is_false":
            controls[
                "private_false"
            ][
                "result"
            ]
            is False
            and controls[
                "private_false"
            ][
                "exception"
            ]
            is None,

        "private_unknown_requires_positive_evidence":
            controls[
                "private_unknown"
            ][
                "result"
            ]
            is False
            and controls[
                "private_unknown"
            ][
                "exception"
            ]
            is None,
    }

    print()
    print(
        "BOOL CONTROL CHECKS:"
    )

    for name, passed in bool_controls.items():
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
    print("3. ADDITIVE TRI-STATE CONTRACT")
    print("=" * 120)

    contract = {
        "compatibility":
            (
                "Existing is_in_force_eli() bool API MUST remain "
                "behaviorally unchanged."
            ),

        "new_enum":
            {
                "name":
                    "InForceStatus",

                "members":
                    {
                        "TRUE":
                            "true",

                        "FALSE":
                            "false",

                        "UNKNOWN":
                            "unknown",
                    },
            },

        "new_resolver":
            {
                "name":
                    "get_in_force_status_eli",

                "return_type":
                    "InForceStatus",

                "explicit_true_uri":
                    "InForceStatus.TRUE",

                "explicit_false_uri":
                    "InForceStatus.FALSE",

                "missing_status":
                    "InForceStatus.UNKNOWN",

                "unrecognized_status":
                    "InForceStatus.UNKNOWN",

                "dated_missing_status_with_oj_true":
                    "InForceStatus.TRUE",

                "dated_missing_status_with_oj_false":
                    "InForceStatus.FALSE",

                "dated_missing_status_with_oj_missing":
                    "InForceStatus.UNKNOWN",

                "http_request_failure":
                    (
                        "propagate requests.RequestException; transport "
                        "failure is not silently reclassified as a legal status"
                    ),

                "multiple_meta_precedence":
                    "NOT DEFINED IN P1-06S4",
            },

        "ranking":
            (
                "Existing _is_in_force_eli_confirmed() behavior remains "
                "frozen in this phase."
            ),
    }

    print(
        json.dumps(
            contract,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("4. PRODUCT GAP PROBE")
    print("=" * 120)

    enum_observation = (
        enum_contract_observation()
    )

    resolver_observation = (
        resolver_contract_observation()
    )

    print(
        "InForceStatus:"
    )
    print(
        json.dumps(
            enum_observation,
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
            resolver_observation,
            ensure_ascii=False,
            indent=2,
        )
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
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "all_existing_bool_controls_green":
            all(
                bool_controls.values()
            ),

        "tri_state_enum_contract_present":
            enum_observation[
                "contract_match"
            ]
            is True,

        "tri_state_public_resolver_present":
            resolver_observation[
                "contract_match"
            ]
            is True,

        "frozen_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    intended_failures = [
        "tri_state_enum_contract_present",
        "tri_state_public_resolver_present",
    ]

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    unexpected_failures = [
        name
        for name
        in failing
        if name
        not in intended_failures
    ]

    missing_intended_failures = [
        name
        for name
        in intended_failures
        if name
        not in failing
    ]

    clean_red = (
        failing
        == intended_failures
        and unexpected_failures
        == []
        and missing_intended_failures
        == []
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            PHASE,

        "purpose":
            (
                "Define and prove the additive public tri-state in-force "
                "status gap after S2/S3 established real TRUE/FALSE values "
                "and controlled UNKNOWN semantics. Preserve historical "
                "is_in_force_eli() bool behavior and ranking helper behavior. "
                "The clean RED is limited to the absence of the explicit "
                "InForceStatus enum and get_in_force_status_eli() resolver."
            ),

        "evidence_basis":
            {
                "s2":
                    (
                        "Real EUR-Lex pages established "
                        "InForce-inForce and InForce-notInForce values, "
                        "plus a dated CRR page whose missing status is "
                        "successfully resolved through /oj."
                    ),

                "s3":
                    (
                        "Controlled valid fixtures established semantic "
                        "UNKNOWN: public historical bool returns True while "
                        "private confirmed ranking returns False."
                    ),
            },

        "contract_defined":
            True,

        "contract":
            contract,

        "existing_controls":
            controls,

        "bool_control_checks":
            bool_controls,

        "product_gap_probe":
            {
                "enum":
                    enum_observation,

                "resolver":
                    resolver_observation,
            },

        "checks":
            checks,

        "intended_failures":
            intended_failures,

        "failing_checks":
            failing,

        "unexpected_failures":
            unexpected_failures,

        "missing_intended_failures":
            missing_intended_failures,

        "clean_red":
            clean_red,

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
    print("5. ASSERTIONS / RED CLASSIFICATION")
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
    print(
        "Intended failures:",
        intended_failures,
    )

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Unexpected failures:",
        unexpected_failures,
    )

    print(
        "Missing intended failures:",
        missing_intended_failures,
    )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)

    print(
        "Clean P1-06S4 RED:",
        clean_red,
    )

    print(
        "Contract defined:",
        True,
    )

    print(
        "Production code modified:",
        False,
    )

    print(
        "Network used:",
        False,
    )

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return (
        0
        if clean_red
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
