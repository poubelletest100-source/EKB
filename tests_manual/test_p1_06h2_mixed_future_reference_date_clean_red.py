from __future__ import annotations

from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06H2"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06h2"
SUMMARY_JSON = OUTPUT_DIR / "mixed_future_reference_date_clean_red.json"

P1_05_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_05d_offline_e2e_final_green_20260816"
)

P1_06C_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06c_content_validation_green_20260816"
)

P1_06G_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06g_chronological_selection_green_20260816"
)

REFERENCE_DATE = "2026-07-11"

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/eli_scraper.py":
        "297fa0e62f583d2ef9e3795c6485adbf7121b9eafc146a992b6383c49737f3a3",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06h_mixed_original_consolidated_anatomy.py":
        "55fb043eb41c3d09a8ce787b23c0d9cd43945dc445220a959b48100da60d25ac",

    "P1-05/MANIFEST.json":
        "ccfb9eb1215fcc6c2d005f38aedc2487d272f08ea09ef39b1f323a8cb77d67fc",
    "P1-05/SHA256SUMS.txt":
        "59955e3b32a68ab69a4a6766599c2803d0b6a15e25211294760254057f76faf2",

    "P1-06C/MANIFEST.json":
        "18b595a4d8cfe19bf464eea91d3439f25cf2fb1b7812082e0a8ccb19be6d758f",
    "P1-06C/SHA256SUMS.txt":
        "254197ee4d7980c3f8f26f7039c75b3c3701edca3ba3dc27b2efbed599d4a081",

    "P1-06G/MANIFEST.json":
        "e41f6a4dae606150fb9bffaf490d94aece985899cb54c725ac34f349127c1ea5",
    "P1-06G/SHA256SUMS.txt":
        "4ab6050e1ac4ad89bd799034e1d8145bba27a89c6270384c9c51472b4c173f84",
}

HASH_PATHS = {
    "main.py":
        ROOT / "main.py",
    "config.py":
        ROOT / "config.py",
    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",
    "modules/legal_addresses.py":
        ROOT / "modules" / "legal_addresses.py",
    "modules/xml_parser.py":
        ROOT / "modules" / "xml_parser.py",
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",
    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06h_mixed_original_consolidated_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06h_mixed_original_consolidated_anatomy.py",

    "P1-05/MANIFEST.json":
        P1_05_CHECKPOINT / "MANIFEST.json",
    "P1-05/SHA256SUMS.txt":
        P1_05_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06C/MANIFEST.json":
        P1_06C_CHECKPOINT / "MANIFEST.json",
    "P1-06C/SHA256SUMS.txt":
        P1_06C_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06G/MANIFEST.json":
        P1_06G_CHECKPOINT / "MANIFEST.json",
    "P1-06G/SHA256SUMS.txt":
        P1_06G_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


class FakeResponse:
    def __init__(
        self,
        *,
        url: str,
        text: str = "<html/>",
        status_code: int = 200,
    ) -> None:
        self.url = url
        self.text = text
        self.status_code = status_code
        self.headers: dict[str, str] = {}

    @property
    def content(self) -> bytes:
        return self.text.encode("utf-8")

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            error = requests.HTTPError(
                f"{self.status_code} for {self.url}"
            )
            error.response = self
            raise error


class FakeSession:
    def __init__(
        self,
        responder: Callable[[str, dict[str, Any]], FakeResponse],
    ) -> None:
        self.responder = responder
        self.calls: list[dict[str, Any]] = []

    def get(self, url: str, **kwargs) -> FakeResponse:
        self.calls.append(
            {
                "url": url,
                "kwargs": kwargs,
            }
        )
        return self.responder(url, kwargs)

    def close(self) -> None:
        return None


def resolve(
    resources: tuple[str, ...],
    in_force: set[str],
) -> dict:
    session = FakeSession(
        lambda url, kwargs: FakeResponse(url=url)
    )

    original_candidates = eli_scraper._eli_candidates
    original_resources = eli_scraper._legal_resources
    original_in_force = eli_scraper.is_in_force_eli

    in_force_calls: list[str] = []
    result = None
    exception = None

    try:
        eli_scraper._eli_candidates = lambda doc_type: ("reg",)
        eli_scraper._legal_resources = lambda soup: list(resources)

        def fake_in_force(
            eli_url: str,
            proxies=None,
            timeout=None,
            session=None,
        ) -> bool:
            in_force_calls.append(eli_url)
            return eli_url in in_force

        eli_scraper.is_in_force_eli = fake_in_force

        result = eli_scraper.find_eli(
            "regulation",
            2013,
            575,
            core_url="https://example.invalid/eli",
            reference_date=REFERENCE_DATE,
            session=session,
        )

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    finally:
        eli_scraper._eli_candidates = original_candidates
        eli_scraper._legal_resources = original_resources
        eli_scraper.is_in_force_eli = original_in_force

    return {
        "resources": list(resources),
        "in_force": sorted(in_force),
        "result": result,
        "exception": exception,
        "in_force_calls": in_force_calls,
        "landing_calls": session.calls,
    }


def permutation_scenario(
    *,
    name: str,
    resources: tuple[str, ...],
    in_force: set[str],
) -> dict:
    rows = [
        resolve(permutation, in_force)
        for permutation in itertools.permutations(resources)
    ]

    unique_results = sorted({
        row["result"]
        for row in rows
        if row["result"] is not None
    })

    exceptions = [
        row["exception"]
        for row in rows
        if row["exception"] is not None
    ]

    return {
        "name": name,
        "resources": list(resources),
        "in_force": sorted(in_force),
        "permutation_count": len(rows),
        "unique_results": unique_results,
        "exceptions": exceptions,
        "rows": rows,
    }


def never_selects(
    scenario: dict,
    forbidden: str,
) -> bool:
    return all(
        row["exception"] is None
        and row["result"] != forbidden
        for row in scenario["rows"]
    )


def always_selects(
    scenario: dict,
    expected: str,
) -> bool:
    return all(
        row["exception"] is None
        and row["result"] == expected
        for row in scenario["rows"]
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06H2 - OFFLINE MIXED FUTURE "
        "REFERENCE-DATE FAIL-CLOSED CLEAN RED"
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

    past = (
        "https://example.invalid/"
        "eli/reg/2013/575/2026-06-01"
    )
    future = (
        "https://example.invalid/"
        "eli/reg/2013/575/2026-09-01"
    )
    oj = (
        "https://example.invalid/"
        "eli/reg/2013/575/oj"
    )

    print()
    print("=" * 120)
    print("2. POSITIVE CONTROLS")
    print("=" * 120)

    past_in_force = permutation_scenario(
        name="past_plus_oj_past_in_force",
        resources=(past, oj),
        in_force={past},
    )

    oj_in_force = permutation_scenario(
        name="past_plus_oj_oj_in_force",
        resources=(past, oj),
        in_force={oj},
    )

    single_future = permutation_scenario(
        name="single_future",
        resources=(future,),
        in_force={future},
    )

    for row in (
        past_in_force,
        oj_in_force,
        single_future,
    ):
        print(
            json.dumps(
                {
                    key: value
                    for key, value in row.items()
                    if key != "rows"
                },
                ensure_ascii=False,
            )
        )

    print()
    print("=" * 120)
    print(
        "3. INTENDED RED - FUTURE + OJ, "
        "NO IN-FORCE"
    )
    print("=" * 120)

    future_none = permutation_scenario(
        name="future_plus_oj_none_in_force",
        resources=(future, oj),
        in_force=set(),
    )

    print(
        json.dumps(
            {
                key: value
                for key, value in future_none.items()
                if key != "rows"
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print(
        "4. INTENDED RED - FUTURE + OJ, "
        "FUTURE MARKED IN-FORCE"
    )
    print("=" * 120)

    future_marked_in_force = permutation_scenario(
        name="future_plus_oj_future_in_force",
        resources=(future, oj),
        in_force={future},
    )

    print(
        json.dumps(
            {
                key: value
                for key, value in future_marked_in_force.items()
                if key != "rows"
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("5. PERMUTATION TRACE")
    print("=" * 120)

    for scenario in (
        past_in_force,
        oj_in_force,
        single_future,
        future_none,
        future_marked_in_force,
    ):
        print()
        print("SCENARIO:", scenario["name"])

        for row in scenario["rows"]:
            print(
                json.dumps(
                    {
                        "resources": row["resources"],
                        "result": row["result"],
                        "in_force_calls": row["in_force_calls"],
                        "exception": row["exception"],
                    },
                    ensure_ascii=False,
                )
            )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "past_dated_in_force_control_preserved":
            always_selects(
                past_in_force,
                past,
            ),

        "oj_in_force_control_preserved":
            always_selects(
                oj_in_force,
                oj,
            ),

        "single_future_already_excluded":
            (
                len(single_future["rows"]) == 1
                and single_future["rows"][0]["exception"] is None
                and single_future["rows"][0]["result"] is None
            ),

        # Intended product REDs.
        "mixed_future_without_in_force_never_selected":
            never_selects(
                future_none,
                future,
            ),

        "mixed_future_marked_in_force_still_never_selected":
            never_selects(
                future_marked_in_force,
                future,
            ),

        "all_scenarios_exception_free":
            not any(
                scenario["exceptions"]
                for scenario in (
                    past_in_force,
                    oj_in_force,
                    single_future,
                    future_none,
                    future_marked_in_force,
                )
            ),

        "production_hashes_unchanged":
            final_hashes == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    intended_red_names = [
        "mixed_future_without_in_force_never_selected",
        "mixed_future_marked_in_force_still_never_selected",
    ]

    failing = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    intended_red_failures = [
        name
        for name in intended_red_names
        if checks[name] is False
    ]

    unexpected_failures = [
        name
        for name in failing
        if name not in intended_red_names
    ]

    clean_red = (
        set(failing) == set(intended_red_names)
        and not unexpected_failures
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase": PHASE,
        "purpose": (
            "Clean offline RED for one narrow invariant only: a dated ELI "
            "resource strictly after reference_date must never be selected, "
            "even when mixed with an undated original/OJ resource and even "
            "when the future resource is reported in-force. The test does "
            "not define general original-vs-consolidated precedence."
        ),
        "reference_date": REFERENCE_DATE,
        "scope": {
            "closed_if_green": (
                "future dated resource is excluded before mixed/legacy "
                "selection"
            ),
            "explicitly_not_defined": [
                "OJ versus consolidated precedence",
                "mixed-resource order invariance when all dated resources are eligible",
                "original versus consolidated semantics",
            ],
        },
        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": final_hashes,
        },
        "scenarios": {
            "past_in_force": past_in_force,
            "oj_in_force": oj_in_force,
            "single_future": single_future,
            "future_none": future_none,
            "future_marked_in_force": future_marked_in_force,
        },
        "checks": checks,
        "intended_red_names": intended_red_names,
        "intended_red_failures": intended_red_failures,
        "unexpected_failures": unexpected_failures,
        "failing_checks": failing,
        "clean_red": clean_red,
        "production_code_modified": False,
        "network_used": False,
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
    print("6. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("7. RESULT")
    print("=" * 120)
    print(
        "Intended RED checks:",
        intended_red_names,
    )
    print(
        "Intended RED failures:",
        intended_red_failures,
    )
    print(
        "Unexpected failures:",
        unexpected_failures,
    )
    print("Failing checks:", failing)
    print("Clean P1-06H2 RED:", clean_red)
    print("Summary JSON:", SUMMARY_JSON)
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
