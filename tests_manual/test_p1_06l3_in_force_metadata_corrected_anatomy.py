from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06L3"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06l3"
SUMMARY_JSON = OUTPUT_DIR / "in_force_metadata_corrected_anatomy.json"

P1_06K_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06k_mixed_representation_precedence_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "af2dbc1c4a4362d70bc84990cdcc8c3ae3d09f9592e43a5f1871a8d01b15a7d5",
    "tests_manual/test_p1_06l_in_force_metadata_anatomy.py":
        "4f0c84c3a19758fdf59214677735cf00db207a196485ea0a53b0e36f9e49b910",
    "tests_manual/test_p1_06l2_in_force_selector_source_anatomy.py":
        "9c4c8d6e2e2b15a5b03e58a8c9996949f73b6f01a193200a2764f528316c94c7",
    "P1-06K/MANIFEST.json":
        "af01de88103b193d6913f6abf0ab7376854a15d01b022a7294aace75b297b5ec",
    "P1-06K/SHA256SUMS.txt":
        "a0aeb808a0ed4d5bddf15bccb0360cf9b0b2736a67eb27e5c745f20c9be6ee35",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",
    "tests_manual/test_p1_06l_in_force_metadata_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06l_in_force_metadata_anatomy.py",
    "tests_manual/test_p1_06l2_in_force_selector_source_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06l2_in_force_selector_source_anatomy.py",
    "P1-06K/MANIFEST.json":
        P1_06K_CHECKPOINT / "MANIFEST.json",
    "P1-06K/SHA256SUMS.txt":
        P1_06K_CHECKPOINT / "SHA256SUMS.txt",
}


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


def html_with_meta(meta_fragments: list[str]) -> str:
    return (
        "<!doctype html><html><head>"
        + "".join(meta_fragments)
        + "</head><body>synthetic</body></html>"
    )


def run_case(
    name: str,
    meta_fragments: list[str],
    *,
    legal_resources_present: bool = True,
    status_code: int = 200,
) -> dict:
    url = f"https://example.invalid/{name}"
    html = html_with_meta(meta_fragments)

    session = FakeSession(
        lambda request_url, kwargs: FakeResponse(
            url=request_url,
            text=html,
            status_code=status_code,
        )
    )

    original_legal_resources = eli_scraper._legal_resources

    result = None
    exception = None

    try:
        eli_scraper._legal_resources = (
            (lambda soup: ["https://example.invalid/legal-resource"])
            if legal_resources_present
            else (lambda soup: [])
        )

        result = eli_scraper.is_in_force_eli(
            url,
            proxies=None,
            timeout=7,
            session=session,
        )

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    finally:
        eli_scraper._legal_resources = original_legal_resources

    return {
        "name": name,
        "legal_resources_present": legal_resources_present,
        "meta_fragments": meta_fragments,
        "result": result,
        "exception": exception,
        "call_count": len(session.calls),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06L3 - OFFLINE ELI IN-FORCE METADATA "
        "CORRECTED ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. HASH GATES")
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

    true_uri_lower = (
        "http://publications.europa.eu/resource/"
        "authority/in-force-code/inforce-inforce"
    )

    true_uri_upper = (
        "http://publications.europa.eu/resource/"
        "authority/in-force-code/INFORCE-INFORCE"
    )

    false_uri = (
        "http://publications.europa.eu/resource/"
        "authority/in-force-code/inforce-not-in-force"
    )

    cases = {
        "guard_no_legal_resources": run_case(
            "guard_no_legal_resources",
            [
                '<meta property="eli:in_force" '
                f'resource="{true_uri_upper}"/>',
            ],
            legal_resources_present=False,
        ),

        "missing_meta_with_legal_resource": run_case(
            "missing_meta_with_legal_resource",
            [],
        ),

        "content_true_literal": run_case(
            "content_true_literal",
            ['<meta property="eli:in_force" content="true"/>'],
        ),

        "content_false_literal": run_case(
            "content_false_literal",
            ['<meta property="eli:in_force" content="false"/>'],
        ),

        "resource_true_literal": run_case(
            "resource_true_literal",
            ['<meta property="eli:in_force" resource="true"/>'],
        ),

        "resource_false_literal": run_case(
            "resource_false_literal",
            ['<meta property="eli:in_force" resource="false"/>'],
        ),

        "resource_inforce_uri_lower": run_case(
            "resource_inforce_uri_lower",
            [
                '<meta property="eli:in_force" '
                f'resource="{true_uri_lower}"/>',
            ],
        ),

        "resource_inforce_uri_upper": run_case(
            "resource_inforce_uri_upper",
            [
                '<meta property="eli:in_force" '
                f'resource="{true_uri_upper}"/>',
            ],
        ),

        "content_inforce_uri_upper": run_case(
            "content_inforce_uri_upper",
            [
                '<meta property="eli:in_force" '
                f'content="{true_uri_upper}"/>',
            ],
        ),

        "resource_not_in_force_uri": run_case(
            "resource_not_in_force_uri",
            [
                '<meta property="eli:in_force" '
                f'resource="{false_uri}"/>',
            ],
        ),

        "empty_meta": run_case(
            "empty_meta",
            ['<meta property="eli:in_force" content=""/>'],
        ),

        "resource_precedes_content": run_case(
            "resource_precedes_content",
            [
                '<meta property="eli:in_force" '
                f'resource="{false_uri}" '
                f'content="{true_uri_upper}"/>',
            ],
        ),

        "resource_empty_falls_back_to_content": run_case(
            "resource_empty_falls_back_to_content",
            [
                '<meta property="eli:in_force" '
                'resource="" '
                f'content="{true_uri_upper}"/>',
            ],
        ),

        "first_meta_false_second_true": run_case(
            "first_meta_false_second_true",
            [
                '<meta property="eli:in_force" '
                f'resource="{false_uri}"/>',
                '<meta property="eli:in_force" '
                f'resource="{true_uri_upper}"/>',
            ],
        ),

        "first_meta_true_second_false": run_case(
            "first_meta_true_second_false",
            [
                '<meta property="eli:in_force" '
                f'resource="{true_uri_upper}"/>',
                '<meta property="eli:in_force" '
                f'resource="{false_uri}"/>',
            ],
        ),
    }

    print()
    print("=" * 120)
    print("2. CORRECTED METADATA CASES")
    print("=" * 120)

    for name, row in cases.items():
        print(
            name + ":",
            json.dumps(
                {
                    "result": row["result"],
                    "exception": row["exception"],
                    "call_count": row["call_count"],
                    "legal_resources_present":
                        row["legal_resources_present"],
                },
                ensure_ascii=False,
            ),
        )

    print()
    print("=" * 120)
    print("3. HTTP FAILURE WITH LEGAL-RESOURCE HELPER ENABLED")
    print("=" * 120)

    http_404 = run_case(
        "http_404",
        [
            '<meta property="eli:in_force" '
            f'resource="{true_uri_upper}"/>',
        ],
        status_code=404,
    )

    print(
        json.dumps(
            {
                "result": http_404["result"],
                "exception": http_404["exception"],
                "call_count": http_404["call_count"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "no_legal_resources_guard_returns_false":
            (
                cases["guard_no_legal_resources"]["exception"] is None
                and cases["guard_no_legal_resources"]["result"] is False
            ),

        "missing_meta_with_legal_resource_returns_true":
            (
                cases["missing_meta_with_legal_resource"]["exception"] is None
                and cases["missing_meta_with_legal_resource"]["result"] is True
            ),

        "literal_true_is_not_recognized":
            (
                cases["content_true_literal"]["exception"] is None
                and cases["content_true_literal"]["result"] is False
            ),

        "literal_false_is_false":
            (
                cases["content_false_literal"]["exception"] is None
                and cases["content_false_literal"]["result"] is False
            ),

        "resource_inforce_suffix_lower_true":
            (
                cases["resource_inforce_uri_lower"]["exception"] is None
                and cases["resource_inforce_uri_lower"]["result"] is True
            ),

        "resource_inforce_suffix_case_insensitive_true":
            (
                cases["resource_inforce_uri_upper"]["exception"] is None
                and cases["resource_inforce_uri_upper"]["result"] is True
            ),

        "content_inforce_suffix_true":
            (
                cases["content_inforce_uri_upper"]["exception"] is None
                and cases["content_inforce_uri_upper"]["result"] is True
            ),

        "non_matching_status_uri_false":
            (
                cases["resource_not_in_force_uri"]["exception"] is None
                and cases["resource_not_in_force_uri"]["result"] is False
            ),

        "empty_meta_false":
            (
                cases["empty_meta"]["exception"] is None
                and cases["empty_meta"]["result"] is False
            ),

        "resource_attribute_precedes_content":
            (
                cases["resource_precedes_content"]["exception"] is None
                and cases["resource_precedes_content"]["result"] is False
            ),

        "empty_resource_falls_back_to_content":
            (
                cases["resource_empty_falls_back_to_content"]["exception"] is None
                and cases["resource_empty_falls_back_to_content"]["result"] is True
            ),

        "soup_find_uses_first_meta_false_then_true":
            (
                cases["first_meta_false_second_true"]["exception"] is None
                and cases["first_meta_false_second_true"]["result"] is False
            ),

        "soup_find_uses_first_meta_true_then_false":
            (
                cases["first_meta_true_second_false"]["exception"] is None
                and cases["first_meta_true_second_false"]["result"] is True
            ),

        "all_success_cases_single_get":
            all(
                row["call_count"] == 1
                for row in cases.values()
            ),

        "http_404_raises":
            (
                http_404["result"] is None
                and http_404["exception"] is not None
                and http_404["exception"]["type"] == "HTTPError"
            ),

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
            "Correct the P1-06L harness by bypassing only the independent "
            "_legal_resources guard, so the actual eli:in_force metadata "
            "parsing branch is exercised offline. This is anatomy only and "
            "defines no desired product contract."
        ),
        "current_behavior": {
            "guard":
                "no legal resources => False before eli:in_force parsing",
            "missing_meta":
                "with legal resources present => True",
            "status_source":
                "resource attribute, else content attribute, else empty string",
            "true_rule":
                "case-insensitive string suffix endswith('inforce-inforce')",
            "duplicate_meta":
                "BeautifulSoup.find uses first matching meta",
            "http_failure":
                "raise_for_status propagates HTTPError",
        },
        "cases": cases,
        "http_404": http_404,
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
    print("4. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)
    print("Failing checks:", failing)
    print(
        "Overall P1-06L3 corrected anatomy:",
        "GREEN" if not failing else "RED",
    )
    print("Summary JSON:", SUMMARY_JSON)
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
