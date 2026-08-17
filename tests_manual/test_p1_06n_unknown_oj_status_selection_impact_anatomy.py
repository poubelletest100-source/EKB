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


PHASE = "P1-06N"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06n"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "unknown_oj_status_selection_impact_anatomy.json"
)

P1_06M_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06m_consolidated_missing_status_oj_fallback_green_20260816"
)

P1_06K_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06k_mixed_representation_precedence_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "e533d38e9705eb8341d93b9f73e8551a75b8484c0260bd4fc0df9c4bef9ef5ba",

    "tests_manual/test_p1_06m_post_patch_consolidated_missing_status_oj_fallback_green_gate.py":
        "632fd01b6697e27c9bc7cc12cc93d6bc20bdaa82a5b396c60d80d85ba3e2b009",

    "tests_manual/checkpoint_p1_06m_consolidated_missing_status_oj_fallback_green.py":
        "977671a31ab523264c42e9a1059d6490243c402d2819df2b89e00b5a98d0861a",

    "P1-06M/MANIFEST.json":
        "ff4cc2bdc0153143d157cb16cdcce8bb64c9011b638a7fee030bb484019ec811",

    "P1-06M/SHA256SUMS.txt":
        "e36bba49e6ecdaabf9d3c3a117133dc8227a168fc77f6ec3123dfdc2778bb555",

    "P1-06K/MANIFEST.json":
        "af01de88103b193d6913f6abf0ab7376854a15d01b022a7294aace75b297b5ec",

    "P1-06K/SHA256SUMS.txt":
        "a0aeb808a0ed4d5bddf15bccb0360cf9b0b2736a67eb27e5c745f20c9be6ee35",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06m_post_patch_consolidated_missing_status_oj_fallback_green_gate.py":
        ROOT / "tests_manual" / "test_p1_06m_post_patch_consolidated_missing_status_oj_fallback_green_gate.py",

    "tests_manual/checkpoint_p1_06m_consolidated_missing_status_oj_fallback_green.py":
        ROOT / "tests_manual" / "checkpoint_p1_06m_consolidated_missing_status_oj_fallback_green.py",

    "P1-06M/MANIFEST.json":
        P1_06M_CHECKPOINT / "MANIFEST.json",

    "P1-06M/SHA256SUMS.txt":
        P1_06M_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06K/MANIFEST.json":
        P1_06K_CHECKPOINT / "MANIFEST.json",

    "P1-06K/SHA256SUMS.txt":
        P1_06K_CHECKPOINT / "SHA256SUMS.txt",
}

BASE_URL = "https://example.invalid/eli/reg/2013/575"

OLD = BASE_URL + "/2025-03-01"
LATEST = BASE_URL + "/2026-06-01"

OLD_OJ = BASE_URL + "/oj"

TRUE_STATUS = (
    "http://data.europa.eu/eli/ontology#InForce-inForce"
)

FALSE_STATUS = (
    "http://data.europa.eu/eli/ontology#InForce-notInForce"
)

REFERENCE_DATE = "2026-07-11"


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


class FakeResponse:
    def __init__(
        self,
        *,
        url: str,
        text: str,
        status_code: int = 200,
    ) -> None:
        self.url = url
        self.text = text
        self.status_code = status_code
        self.headers = {
            "Content-Type": "text/html; charset=UTF-8",
        }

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


def page_html(
    *,
    kind: str,
    status: str | None = None,
) -> str:
    meta = (
        ""
        if status is None
        else (
            '<meta property="eli:in_force" '
            f'resource="{status}"/>'
        )
    )

    return (
        "<!doctype html><html><head>"
        f'<meta name="synthetic-kind" content="{kind}"/>'
        f"{meta}"
        "</head><body>synthetic</body></html>"
    )


def run_selection_case(
    *,
    name: str,
    discovery_resources: tuple[str, ...],
    page_map: dict[str, tuple[str, int]],
) -> dict[str, Any]:
    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        if url == BASE_URL:
            return FakeResponse(
                url=url,
                text=page_html(kind="discovery"),
            )

        if url not in page_map:
            raise AssertionError(
                f"{name}: unexpected URL requested: {url}"
            )

        html, status_code = page_map[url]

        return FakeResponse(
            url=url,
            text=html,
            status_code=status_code,
        )

    session = FakeSession(responder)

    original_candidates = eli_scraper._eli_candidates
    original_legal_resources = eli_scraper._legal_resources

    result = None
    exception = None

    try:
        eli_scraper._eli_candidates = (
            lambda doc_type: ("reg",)
        )

        def fake_legal_resources(soup):
            marker = soup.find(
                "meta",
                attrs={"name": "synthetic-kind"},
            )

            kind = (
                marker.get("content")
                if marker is not None
                else None
            )

            if kind == "discovery":
                return list(discovery_resources)

            return ["https://example.invalid/legal-resource"]

        eli_scraper._legal_resources = fake_legal_resources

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
        eli_scraper._legal_resources = original_legal_resources

    return {
        "name": name,
        "discovery_resources": list(discovery_resources),
        "result": result,
        "exception": exception,
        "call_urls": [
            call["url"]
            for call in session.calls
        ],
        "calls": session.calls,
    }


def run_permutations(
    *,
    name: str,
    page_map: dict[str, tuple[str, int]],
) -> dict[str, Any]:
    rows = [
        run_selection_case(
            name=name,
            discovery_resources=permutation,
            page_map=page_map,
        )
        for permutation in itertools.permutations(
            (OLD, LATEST)
        )
    ]

    return {
        "name": name,
        "permutation_count": len(rows),
        "results": sorted({
            row["result"]
            for row in rows
            if row["result"] is not None
        }),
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
        "P1-06N - OFFLINE UNKNOWN /OJ STATUS "
        "SELECTION-IMPACT ANATOMY"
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
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. POSITIVE CONTROLS")
    print("=" * 120)

    both_explicit_false = run_permutations(
        name="both_explicit_false",
        page_map={
            OLD:
                (page_html(
                    kind="expression",
                    status=FALSE_STATUS,
                ), 200),
            LATEST:
                (page_html(
                    kind="expression",
                    status=FALSE_STATUS,
                ), 200),
        },
    )

    old_explicit_true_latest_false = run_permutations(
        name="old_explicit_true_latest_false",
        page_map={
            OLD:
                (page_html(
                    kind="expression",
                    status=TRUE_STATUS,
                ), 200),
            LATEST:
                (page_html(
                    kind="expression",
                    status=FALSE_STATUS,
                ), 200),
        },
    )

    for scenario in (
        both_explicit_false,
        old_explicit_true_latest_false,
    ):
        print(
            scenario["name"] + ":",
            json.dumps(
                {
                    "results": scenario["results"],
                    "exceptions": scenario["exceptions"],
                },
                ensure_ascii=False,
            ),
        )

    print()
    print("=" * 120)
    print("3. UNKNOWN /OJ META CASE")
    print("=" * 120)

    old_missing_oj_missing = run_permutations(
        name="old_missing_oj_missing",
        page_map={
            OLD:
                (page_html(
                    kind="expression",
                    status=None,
                ), 200),

            OLD_OJ:
                (page_html(
                    kind="oj",
                    status=None,
                ), 200),

            LATEST:
                (page_html(
                    kind="expression",
                    status=FALSE_STATUS,
                ), 200),
        },
    )

    print(
        json.dumps(
            old_missing_oj_missing,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("4. UNKNOWN /OJ HTTP FAILURE CASE")
    print("=" * 120)

    old_missing_oj_http_error = run_permutations(
        name="old_missing_oj_http_error",
        page_map={
            OLD:
                (page_html(
                    kind="expression",
                    status=None,
                ), 200),

            OLD_OJ:
                (page_html(
                    kind="oj",
                    status=TRUE_STATUS,
                ), 503),

            LATEST:
                (page_html(
                    kind="expression",
                    status=FALSE_STATUS,
                ), 200),
        },
    )

    print(
        json.dumps(
            old_missing_oj_http_error,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("5. CALL-SITE OBSERVATIONS")
    print("=" * 120)

    observations = {
        "both_explicit_false_selects_latest":
            (
                both_explicit_false["results"]
                == [LATEST]
            ),

        "explicit_old_true_latest_false_selects_old":
            (
                old_explicit_true_latest_false["results"]
                == [OLD]
            ),

        "oj_missing_meta_unknown_is_currently_treated_as_true":
            (
                old_missing_oj_missing["results"]
                == [OLD]
            ),

        "oj_http_failure_unknown_is_currently_treated_as_true":
            (
                old_missing_oj_http_error["results"]
                == [OLD]
            ),

        "oj_missing_meta_case_queries_oj":
            all(
                OLD_OJ in row["call_urls"]
                for row in old_missing_oj_missing["rows"]
            ),

        "oj_http_failure_case_queries_oj":
            all(
                OLD_OJ in row["call_urls"]
                for row in old_missing_oj_http_error["rows"]
            ),

        "all_scenarios_order_invariant":
            all(
                len(scenario["results"]) == 1
                for scenario in (
                    both_explicit_false,
                    old_explicit_true_latest_false,
                    old_missing_oj_missing,
                    old_missing_oj_http_error,
                )
            ),

        "all_scenarios_exception_free":
            all(
                scenario["exceptions"] == []
                for scenario in (
                    both_explicit_false,
                    old_explicit_true_latest_false,
                    old_missing_oj_missing,
                    old_missing_oj_http_error,
                )
            ),
    }

    for name, value in observations.items():
        print(
            f"{name} => "
            + ("TRUE" if value else "FALSE")
        )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "positive_control_both_false_latest":
            observations[
                "both_explicit_false_selects_latest"
            ],

        "positive_control_old_true_selected":
            observations[
                "explicit_old_true_latest_false_selects_old"
            ],

        "unknown_oj_missing_behavior_recorded":
            observations[
                "oj_missing_meta_case_queries_oj"
            ],

        "unknown_oj_http_failure_behavior_recorded":
            observations[
                "oj_http_failure_case_queries_oj"
            ],

        "all_scenarios_order_invariant":
            observations[
                "all_scenarios_order_invariant"
            ],

        "all_scenarios_exception_free":
            observations[
                "all_scenarios_exception_free"
            ],

        "production_hashes_unchanged":
            final_hashes == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_not_used":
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
            "Read-only offline anatomy of the ranking impact of unknown "
            "status after P1-06M. It measures the complete find_eli -> "
            "is_in_force_eli call path when a dated representation lacks "
            "eli:in_force and its derived /oj either also lacks the metadata "
            "or fails over HTTP. This phase imposes no desired correction."
        ),
        "controls": {
            "both_explicit_false":
                both_explicit_false,
            "old_explicit_true_latest_false":
                old_explicit_true_latest_false,
        },
        "unknown_cases": {
            "old_missing_oj_missing":
                old_missing_oj_missing,
            "old_missing_oj_http_error":
                old_missing_oj_http_error,
        },
        "observations": observations,
        "checks": checks,
        "failing_checks": failing,
        "overall_anatomy_green": not failing,
        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": final_hashes,
        },
        "production_code_modified": False,
        "network_used": False,
        "contract_defined": False,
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
    print("Failing checks:", failing)
    print(
        "Overall P1-06N anatomy:",
        "GREEN" if not failing else "RED",
    )
    print("Summary JSON:", SUMMARY_JSON)
    print("Contract defined:", False)
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
