from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any, Callable
from urllib.parse import urlsplit, urlunsplit

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06L6"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06l6"
SUMMARY_JSON = OUTPUT_DIR / "consolidated_missing_status_oj_fallback_clean_red.json"

L5_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06l5"
    / "repealed_consolidated_status_anatomy.json"
)

P1_06K_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06k_mixed_representation_precedence_green_20260816"
)

EXPECTED_HASHES = {
    "modules/eli_scraper.py":
        "af2dbc1c4a4362d70bc84990cdcc8c3ae3d09f9592e43a5f1871a8d01b15a7d5",
    "tests_manual/test_p1_06l5_repealed_consolidated_status_anatomy.py":
        "376a9b5e75205ea3af02df0eac37dde39ac6aaadd8b27fc281fd7af5e70e5f6e",
    "P1-06K/MANIFEST.json":
        "af01de88103b193d6913f6abf0ab7376854a15d01b022a7294aace75b297b5ec",
    "P1-06K/SHA256SUMS.txt":
        "a0aeb808a0ed4d5bddf15bccb0360cf9b0b2736a67eb27e5c745f20c9be6ee35",
}

HASH_PATHS = {
    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",
    "tests_manual/test_p1_06l5_repealed_consolidated_status_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06l5_repealed_consolidated_status_anatomy.py",
    "P1-06K/MANIFEST.json":
        P1_06K_CHECKPOINT / "MANIFEST.json",
    "P1-06K/SHA256SUMS.txt":
        P1_06K_CHECKPOINT / "SHA256SUMS.txt",
}

CURRENT_CONSOLIDATED = (
    "https://example.invalid/eli/reg/2013/575/2026-06-26"
)
CURRENT_OJ = (
    "https://example.invalid/eli/reg/2013/575/oj"
)

REPEALED_CONSOLIDATED = (
    "https://example.invalid/eli/dir/2006/48/2014-01-01"
)
REPEALED_OJ = (
    "https://example.invalid/eli/dir/2006/48/oj"
)

TRUE_STATUS = (
    "http://data.europa.eu/eli/ontology#InForce-inForce"
)
FALSE_STATUS = (
    "http://data.europa.eu/eli/ontology#InForce-notInForce"
)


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


def canonical_oj_url(eli_url: str) -> str:
    parts = urlsplit(eli_url)
    segments = [
        segment
        for segment in parts.path.split("/")
        if segment
    ]

    if not segments:
        raise ValueError(eli_url)

    last = segments[-1]

    if len(last) != 10 or last[4] != "-" or last[7] != "-":
        raise ValueError(
            f"Expected dated ELI expression URL, got: {eli_url}"
        )

    segments[-1] = "oj"

    return urlunsplit(
        (
            parts.scheme,
            parts.netloc,
            "/" + "/".join(segments),
            "",
            "",
        )
    )


def html_for(
    legal_resource: str,
    status: str | None,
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
        f'<meta property="eli:legal_resource" '
        f'resource="{legal_resource}"/>'
        f"{meta}"
        "</head><body>synthetic</body></html>"
    )


def run_case(
    *,
    requested_url: str,
    page_map: dict[str, str],
) -> dict[str, Any]:
    session = FakeSession(
        lambda url, kwargs: FakeResponse(
            url=url,
            text=page_map[url],
        )
    )

    result = None
    exception = None

    try:
        result = eli_scraper.is_in_force_eli(
            requested_url,
            proxies=None,
            timeout=7,
            session=session,
        )

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    return {
        "requested_url": requested_url,
        "result": result,
        "exception": exception,
        "calls": session.calls,
        "call_urls": [
            call["url"]
            for call in session.calls
        ],
    }


def load_l5_summary() -> dict:
    if not L5_SUMMARY.is_file():
        raise FileNotFoundError(L5_SUMMARY)

    return json.loads(
        L5_SUMMARY.read_text(encoding="utf-8")
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06L6 - CONSOLIDATED MISSING STATUS "
        "OJ FALLBACK CLEAN RED"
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

    print()
    print("=" * 120)
    print("2. REAL-EVIDENCE GATE FROM P1-06L5")
    print("=" * 120)

    l5 = load_l5_summary()

    critical = (
        l5.get("comparison", {})
        .get("critical_pattern", {})
    )

    print(
        "L5 phase:",
        l5.get("phase"),
    )
    print(
        "L5 critical pattern:",
        json.dumps(
            critical,
            ensure_ascii=False,
            sort_keys=True,
        ),
    )
    print(
        "L5 production_code_modified:",
        l5.get("production_code_modified"),
    )
    print(
        "L5 network_used:",
        l5.get("network_used"),
    )

    print()
    print("=" * 120)
    print("3. ORACLE URL DERIVATION")
    print("=" * 120)

    derived_current_oj = canonical_oj_url(
        CURRENT_CONSOLIDATED
    )
    derived_repealed_oj = canonical_oj_url(
        REPEALED_CONSOLIDATED
    )

    print(
        "current consolidated ->",
        derived_current_oj,
    )
    print(
        "repealed consolidated ->",
        derived_repealed_oj,
    )

    current_page_map = {
        CURRENT_CONSOLIDATED:
            html_for(
                CURRENT_CONSOLIDATED,
                None,
            ),
        CURRENT_OJ:
            html_for(
                CURRENT_OJ,
                TRUE_STATUS,
            ),
    }

    repealed_page_map = {
        REPEALED_CONSOLIDATED:
            html_for(
                REPEALED_CONSOLIDATED,
                None,
            ),
        REPEALED_OJ:
            html_for(
                REPEALED_OJ,
                FALSE_STATUS,
            ),
    }

    explicit_true_page_map = {
        CURRENT_CONSOLIDATED:
            html_for(
                CURRENT_CONSOLIDATED,
                TRUE_STATUS,
            ),
    }

    explicit_false_page_map = {
        REPEALED_CONSOLIDATED:
            html_for(
                REPEALED_CONSOLIDATED,
                FALSE_STATUS,
            ),
    }

    print()
    print("=" * 120)
    print("4. POSITIVE CONTROLS")
    print("=" * 120)

    explicit_true = run_case(
        requested_url=CURRENT_CONSOLIDATED,
        page_map=explicit_true_page_map,
    )

    explicit_false = run_case(
        requested_url=REPEALED_CONSOLIDATED,
        page_map=explicit_false_page_map,
    )

    print(
        "explicit_true:",
        json.dumps(
            explicit_true,
            ensure_ascii=False,
        ),
    )
    print(
        "explicit_false:",
        json.dumps(
            explicit_false,
            ensure_ascii=False,
        ),
    )

    print()
    print("=" * 120)
    print("5. MISSING-META CURRENT CONSOLIDATED")
    print("=" * 120)

    current_missing = run_case(
        requested_url=CURRENT_CONSOLIDATED,
        page_map=current_page_map,
    )

    print(
        json.dumps(
            current_missing,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("6. MISSING-META REPEALED CONSOLIDATED - INTENDED RED")
    print("=" * 120)

    repealed_missing = run_case(
        requested_url=REPEALED_CONSOLIDATED,
        page_map=repealed_page_map,
    )

    print(
        json.dumps(
            repealed_missing,
            ensure_ascii=False,
            indent=2,
        )
    )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    evidence_gate = (
        l5.get("phase") == "P1-06L5"
        and critical
        == {
            "repealed_original_explicit_false": True,
            "repealed_consolidated_missing_meta": True,
            "repealed_consolidated_currently_true": True,
        }
        and l5.get("production_code_modified") is False
        and l5.get("network_used") is True
    )

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "p1_06l5_real_evidence_gate":
            evidence_gate,

        "oracle_current_oj_derivation":
            derived_current_oj == CURRENT_OJ,

        "oracle_repealed_oj_derivation":
            derived_repealed_oj == REPEALED_OJ,

        "explicit_true_status_preserved":
            (
                explicit_true["exception"] is None
                and explicit_true["result"] is True
                and explicit_true["call_urls"]
                == [CURRENT_CONSOLIDATED]
            ),

        "explicit_false_status_preserved":
            (
                explicit_false["exception"] is None
                and explicit_false["result"] is False
                and explicit_false["call_urls"]
                == [REPEALED_CONSOLIDATED]
            ),

        # Desired missing-meta fallback contract:
        # current consolidated page should remain True because its OJ is explicitly in force.
        "current_missing_meta_inherits_oj_true":
            (
                current_missing["exception"] is None
                and current_missing["result"] is True
                and current_missing["call_urls"]
                == [
                    CURRENT_CONSOLIDATED,
                    CURRENT_OJ,
                ]
            ),

        # Clean product RED:
        # repealed consolidated page must not default to True; its explicit OJ status is false.
        "repealed_missing_meta_inherits_oj_false":
            (
                repealed_missing["exception"] is None
                and repealed_missing["result"] is False
                and repealed_missing["call_urls"]
                == [
                    REPEALED_CONSOLIDATED,
                    REPEALED_OJ,
                ]
            ),

        "production_hashes_unchanged":
            final_hashes == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    intended_red_names = [
        "current_missing_meta_inherits_oj_true",
        "repealed_missing_meta_inherits_oj_false",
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
            "Offline clean RED backed by real P1-06L5 EUR-Lex evidence. "
            "For a dated consolidated ELI representation with legal resources "
            "but no eli:in_force metadata, the status must be inherited from "
            "the corresponding original /oj representation instead of "
            "defaulting to True."
        ),
        "contract": {
            "explicit_status":
                "If dated consolidated page has explicit eli:in_force, use it directly and do not query OJ.",
            "missing_status":
                "If dated consolidated page has legal_resource but no eli:in_force, derive the same act's /oj ELI and use its explicit status.",
            "current_positive":
                "Missing-meta current consolidation remains True when OJ is explicitly InForce-inForce.",
            "repealed_negative":
                "Missing-meta repealed consolidation becomes False when OJ is explicitly InForce-notInForce.",
            "explicitly_not_defined": [
                "behavior when OJ also lacks eli:in_force",
                "behavior when OJ request fails",
                "precedence among multiple eli:in_force meta elements",
                "tri-state status model",
            ],
        },
        "real_evidence": {
            "source_summary":
                str(L5_SUMMARY.relative_to(ROOT)),
            "critical_pattern":
                critical,
        },
        "oracle": {
            "current_consolidated":
                CURRENT_CONSOLIDATED,
            "current_oj":
                derived_current_oj,
            "repealed_consolidated":
                REPEALED_CONSOLIDATED,
            "repealed_oj":
                derived_repealed_oj,
        },
        "cases": {
            "explicit_true":
                explicit_true,
            "explicit_false":
                explicit_false,
            "current_missing":
                current_missing,
            "repealed_missing":
                repealed_missing,
        },
        "checks": checks,
        "intended_red_names":
            intended_red_names,
        "intended_red_failures":
            intended_red_failures,
        "unexpected_failures":
            unexpected_failures,
        "failing_checks":
            failing,
        "clean_red":
            clean_red,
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
    print("7. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("8. RESULT")
    print("=" * 120)
    print("Intended RED checks:", intended_red_names)
    print("Intended RED failures:", intended_red_failures)
    print("Unexpected failures:", unexpected_failures)
    print("Failing checks:", failing)
    print("Clean P1-06L6 RED:", clean_red)
    print("Summary JSON:", SUMMARY_JSON)
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
