from __future__ import annotations

from datetime import date
from hashlib import sha256
import itertools
import json
from pathlib import Path
import re
import sys
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06J"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06j"
SUMMARY_JSON = OUTPUT_DIR / "mixed_representation_precedence_clean_red.json"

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

P1_06I_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06i_mixed_future_reference_date_green_20260816"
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
        "1116a5ba03d1177b34fc38b9311c3094a9c3a354faee23430ca8b1997d17849a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06h_mixed_original_consolidated_anatomy.py":
        "55fb043eb41c3d09a8ce787b23c0d9cd43945dc445220a959b48100da60d25ac",
    "tests_manual/test_p1_06h2_mixed_future_reference_date_clean_red.py":
        "70d43d67d51bd5386f3183eca49c8eefabd0a4c6e3f6f706c760c5c677a83f05",
    "tests_manual/test_p1_06i_post_patch_mixed_future_reference_date_green_gate.py":
        "cca0e26e18bbc167d6081d27b91e1402989f0d52f4967028bb513d8a504e6c44",
    "tests_manual/checkpoint_p1_06i_mixed_future_reference_date_green.py":
        "ec93c343ea469391f3712256d33000e10cc2f5e3a7c82ea75ad82fc6f13b44e2",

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

    "P1-06I/MANIFEST.json":
        "f3760e8afc41dfdcf65b639f6b4dca19305c63bf600f96f148c9966015700d80",
    "P1-06I/SHA256SUMS.txt":
        "9abc78eb7db5286679c2d2612eea37337a4b683a9e2d13a1e4ba1a3c06433928",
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
    "tests_manual/test_p1_06h2_mixed_future_reference_date_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06h2_mixed_future_reference_date_clean_red.py",
    "tests_manual/test_p1_06i_post_patch_mixed_future_reference_date_green_gate.py":
        ROOT / "tests_manual" / "test_p1_06i_post_patch_mixed_future_reference_date_green_gate.py",
    "tests_manual/checkpoint_p1_06i_mixed_future_reference_date_green.py":
        ROOT / "tests_manual" / "checkpoint_p1_06i_mixed_future_reference_date_green.py",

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

    "P1-06I/MANIFEST.json":
        P1_06I_CHECKPOINT / "MANIFEST.json",
    "P1-06I/SHA256SUMS.txt":
        P1_06I_CHECKPOINT / "SHA256SUMS.txt",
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


def oracle_date(resource_url: str) -> date | None:
    matches = re.findall(
        r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)",
        str(resource_url),
    )

    for value in reversed(matches):
        try:
            return date.fromisoformat(value)
        except ValueError:
            continue

    return None


def oracle_select(
    resources: tuple[str, ...],
    in_force: set[str],
) -> str | None:
    reference = date.fromisoformat(REFERENCE_DATE)

    filtered: list[str] = []

    for resource in resources:
        resource_date = oracle_date(resource)

        if (
            resource_date is not None
            and resource_date > reference
        ):
            continue

        filtered.append(resource)

    if not filtered:
        return None

    dated = [
        resource
        for resource in filtered
        if oracle_date(resource) is not None
    ]

    # Representation-precedence contract:
    # if an eligible dated representation exists, undated original/OJ-like
    # resources are fallback-only and do not participate in version selection.
    if dated:
        ranked = sorted(
            dated,
            key=lambda resource: (
                oracle_date(resource),
                resource,
            ),
            reverse=True,
        )

        in_force_ranked = [
            resource
            for resource in ranked
            if resource in in_force
        ]

        if in_force_ranked:
            return in_force_ranked[0]

        return ranked[0]

    # J deliberately does not define precedence among multiple undated
    # representations. The tested fallback controls use one undated resource.
    if len(filtered) == 1:
        return filtered[0]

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
        "oracle": oracle_select(resources, in_force),
        "actual": result,
        "matches_oracle": (
            exception is None
            and result == oracle_select(resources, in_force)
        ),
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

    oracle_results = sorted({
        row["oracle"]
        for row in rows
        if row["oracle"] is not None
    })

    actual_results = sorted({
        row["actual"]
        for row in rows
        if row["actual"] is not None
    })

    return {
        "name": name,
        "resources": list(resources),
        "in_force": sorted(in_force),
        "permutation_count": len(rows),
        "oracle_unique_results": oracle_results,
        "actual_unique_results": actual_results,
        "oracle_order_invariant": (
            len(oracle_results) <= 1
        ),
        "current_matches_oracle_all_permutations": all(
            row["matches_oracle"]
            for row in rows
        ),
        "exceptions": [
            row["exception"]
            for row in rows
            if row["exception"] is not None
        ],
        "rows": rows,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06J - OFFLINE MIXED REPRESENTATION "
        "PRECEDENCE CLEAN RED"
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

    old = (
        "https://example.invalid/"
        "eli/reg/2013/575/2025-03-01"
    )
    latest = (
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

    only_oj = permutation_scenario(
        name="only_oj",
        resources=(oj,),
        in_force=set(),
    )

    only_dated = permutation_scenario(
        name="only_dated",
        resources=(latest,),
        in_force=set(),
    )

    future_plus_oj = permutation_scenario(
        name="future_plus_oj",
        resources=(future, oj),
        in_force={future},
    )

    mixed_dated_only_in_force = permutation_scenario(
        name="mixed_dated_only_in_force",
        resources=(latest, oj),
        in_force={latest},
    )

    three_way_old_only_in_force = permutation_scenario(
        name="three_way_old_only_in_force",
        resources=(old, latest, oj),
        in_force={old},
    )

    for scenario in (
        only_oj,
        only_dated,
        future_plus_oj,
        mixed_dated_only_in_force,
        three_way_old_only_in_force,
    ):
        print(
            json.dumps(
                {
                    key: value
                    for key, value in scenario.items()
                    if key != "rows"
                },
                ensure_ascii=False,
            )
        )

    print()
    print("=" * 120)
    print("3. INTENDED RED - ONE DATED + OJ, NO IN-FORCE")
    print("=" * 120)

    mixed_none = permutation_scenario(
        name="mixed_none",
        resources=(latest, oj),
        in_force=set(),
    )

    print(
        json.dumps(
            {
                key: value
                for key, value in mixed_none.items()
                if key != "rows"
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("4. INTENDED RED - OJ ONLY MARKED IN-FORCE")
    print("=" * 120)

    mixed_oj_only_in_force = permutation_scenario(
        name="mixed_oj_only_in_force",
        resources=(latest, oj),
        in_force={oj},
    )

    print(
        json.dumps(
            {
                key: value
                for key, value in mixed_oj_only_in_force.items()
                if key != "rows"
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("5. INTENDED RED - DATED + OJ BOTH IN-FORCE")
    print("=" * 120)

    mixed_both = permutation_scenario(
        name="mixed_both",
        resources=(latest, oj),
        in_force={latest, oj},
    )

    print(
        json.dumps(
            {
                key: value
                for key, value in mixed_both.items()
                if key != "rows"
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("6. INTENDED RED - TWO DATED + OJ, NO IN-FORCE")
    print("=" * 120)

    three_way_none = permutation_scenario(
        name="three_way_none",
        resources=(old, latest, oj),
        in_force=set(),
    )

    print(
        json.dumps(
            {
                key: value
                for key, value in three_way_none.items()
                if key != "rows"
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("7. INTENDED RED - TWO DATED + OJ, BOTH DATED IN-FORCE")
    print("=" * 120)

    three_way_two_dated_in_force = permutation_scenario(
        name="three_way_two_dated_in_force",
        resources=(old, latest, oj),
        in_force={old, latest},
    )

    print(
        json.dumps(
            {
                key: value
                for key, value in three_way_two_dated_in_force.items()
                if key != "rows"
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("8. PERMUTATION TRACE")
    print("=" * 120)

    for scenario in (
        mixed_none,
        mixed_oj_only_in_force,
        mixed_both,
        three_way_none,
        three_way_two_dated_in_force,
    ):
        print()
        print("SCENARIO:", scenario["name"])

        for row in scenario["rows"]:
            print(
                json.dumps(
                    {
                        "resources": row["resources"],
                        "oracle": row["oracle"],
                        "actual": row["actual"],
                        "matches_oracle": row["matches_oracle"],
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

        "oracle_only_oj_control":
            only_oj[
                "current_matches_oracle_all_permutations"
            ],

        "oracle_only_dated_control":
            only_dated[
                "current_matches_oracle_all_permutations"
            ],

        "p1_06i_future_plus_oj_control":
            future_plus_oj[
                "current_matches_oracle_all_permutations"
            ],

        "mixed_dated_only_in_force_control":
            mixed_dated_only_in_force[
                "current_matches_oracle_all_permutations"
            ],

        "three_way_old_only_in_force_preserves_g_policy":
            three_way_old_only_in_force[
                "current_matches_oracle_all_permutations"
            ],

        # Intended product REDs.
        "mixed_none_prefers_dated_representation":
            mixed_none[
                "current_matches_oracle_all_permutations"
            ],

        "mixed_oj_only_in_force_still_prefers_dated_representation":
            mixed_oj_only_in_force[
                "current_matches_oracle_all_permutations"
            ],

        "mixed_both_in_force_prefers_dated_representation":
            mixed_both[
                "current_matches_oracle_all_permutations"
            ],

        "three_way_none_prefers_latest_dated_representation":
            three_way_none[
                "current_matches_oracle_all_permutations"
            ],

        "three_way_two_dated_in_force_applies_g_after_undated_exclusion":
            three_way_two_dated_in_force[
                "current_matches_oracle_all_permutations"
            ],

        "all_scenarios_exception_free":
            not any(
                scenario["exceptions"]
                for scenario in (
                    only_oj,
                    only_dated,
                    future_plus_oj,
                    mixed_dated_only_in_force,
                    three_way_old_only_in_force,
                    mixed_none,
                    mixed_oj_only_in_force,
                    mixed_both,
                    three_way_none,
                    three_way_two_dated_in_force,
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
        "mixed_none_prefers_dated_representation",
        "mixed_oj_only_in_force_still_prefers_dated_representation",
        "mixed_both_in_force_prefers_dated_representation",
        "three_way_none_prefers_latest_dated_representation",
        "three_way_two_dated_in_force_applies_g_after_undated_exclusion",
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
            "Clean offline RED for representation precedence after P1-06I: "
            "when one or more explicitly dated eligible resources exist, "
            "undated original/OJ-like resources are fallback-only; frozen "
            "P1-06G chronological/in-force policy is then applied only to "
            "the eligible dated subset. P1-06I future filtering remains an "
            "upstream hard bound."
        ),
        "reference_date": REFERENCE_DATE,
        "contract": {
            "step_1":
                "exclude explicitly dated resources after reference_date",
            "step_2":
                (
                    "if eligible dated resources remain, exclude undated "
                    "resources from representation selection"
                ),
            "step_3":
                (
                    "apply frozen P1-06G policy to eligible dated subset: "
                    "latest in-force, otherwise latest dated"
                ),
            "step_4":
                (
                    "use undated/OJ-like resource only when no eligible "
                    "dated representation remains"
                ),
            "explicitly_not_defined": [
                "precedence among multiple undated resources",
                "is_in_force_eli missing-meta semantics",
                "changes to P1-06G ranking within dated resources",
            ],
        },
        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": final_hashes,
        },
        "scenarios": {
            "only_oj": only_oj,
            "only_dated": only_dated,
            "future_plus_oj": future_plus_oj,
            "mixed_dated_only_in_force": mixed_dated_only_in_force,
            "three_way_old_only_in_force": three_way_old_only_in_force,
            "mixed_none": mixed_none,
            "mixed_oj_only_in_force": mixed_oj_only_in_force,
            "mixed_both": mixed_both,
            "three_way_none": three_way_none,
            "three_way_two_dated_in_force":
                three_way_two_dated_in_force,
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
    print("9. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("10. RESULT")
    print("=" * 120)
    print("Intended RED checks:", intended_red_names)
    print("Intended RED failures:", intended_red_failures)
    print("Unexpected failures:", unexpected_failures)
    print("Failing checks:", failing)
    print("Clean P1-06J RED:", clean_red)
    print("Summary JSON:", SUMMARY_JSON)
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
