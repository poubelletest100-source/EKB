from __future__ import annotations

from dataclasses import dataclass, asdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
import traceback
from typing import Any

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import eli_scraper
from modules.http_client import build_session


PHASE = "P1-06W2"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06w2"
SUMMARY_JSON = OUTPUT_DIR / "targeted_eli_network_anatomy.json"

V2_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06v2_full_excel_effective_run_scope_preflight_green_20260816"
)

EXPECTED_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",

    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/eli_scraper.py":
        "f35f5f728c830f97f8e098a4df360720651fa63695cab0ff50deda5c9768fae1",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06w_instrumented_full_259_acquisition_campaign.py":
        "5b1a5114e0925429288cea641cf8b04fd2c6b48876066723fe806d609b1028c1",

    "V2/MANIFEST.json":
        "ebf23c0e63d41176e67f2c2bd216e3b93379dd7dbdc1244d1c3ff625e784c1c3",

    "V2/SHA256SUMS.txt":
        "c0843bd55426adcf9b90ad2370cc5728bb7bbbebdc9fab40dd5ab9e83965c379",
}

HASH_PATHS = {
    "main.py":
        ROOT / "main.py",

    "config.py":
        ROOT / "config.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06w_instrumented_full_259_acquisition_campaign.py":
        ROOT
        / "tests_manual"
        / "test_p1_06w_instrumented_full_259_acquisition_campaign.py",

    "V2/MANIFEST.json":
        V2_CHECKPOINT / "MANIFEST.json",

    "V2/SHA256SUMS.txt":
        V2_CHECKPOINT / "SHA256SUMS.txt",
}


PROBES = [
    {
        "celex": "32023R0313",
        "doc_type": "Regulation",
        "year": 2023,
        "number": 313,
        "campaign_status": "SUCCESS",
        "reason": "last W success before the abrupt transition",
    },
    {
        "celex": "32023R0511",
        "doc_type": "Regulation",
        "year": 2023,
        "number": 511,
        "campaign_status": "ELI_NOT_FOUND",
        "reason": "first W failure; official ELI externally confirmed",
    },
    {
        "celex": "32024R1774",
        "doc_type": "Regulation",
        "year": 2024,
        "number": 1774,
        "campaign_status": "ELI_NOT_FOUND",
        "reason": "mid-failure-set DORA delegated regulation; official ELI externally confirmed",
    },
    {
        "celex": "32025R0532",
        "doc_type": "Regulation",
        "year": 2025,
        "number": 532,
        "campaign_status": "ELI_NOT_FOUND",
        "reason": "late-failure-set DORA delegated regulation; official EUR-Lex document confirmed",
    },
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def short_text(response: requests.Response, limit: int = 240) -> str:
    try:
        text = response.text
    except Exception:
        return ""

    text = " ".join(text.split())
    return text[:limit]


@dataclass
class RequestTrace:
    requested_url: str
    status_code: int | None
    final_url: str | None
    history: list[dict[str, Any]]
    content_type: str | None
    retry_after: str | None
    location: str | None
    content_length_header: str | None
    body_length: int | None
    body_prefix: str | None
    elapsed_seconds: float
    exception_type: str | None = None
    exception_message: str | None = None


class TracingSession:
    def __init__(self, wrapped: requests.Session) -> None:
        self.wrapped = wrapped
        self.traces: list[RequestTrace] = []

    def get(self, url: str, *args: Any, **kwargs: Any) -> requests.Response:
        started = time.perf_counter()

        try:
            response = self.wrapped.get(
                url,
                *args,
                **kwargs,
            )

            elapsed = time.perf_counter() - started

            history = [
                {
                    "status_code": item.status_code,
                    "url": str(item.url),
                    "location": item.headers.get("Location"),
                    "content_type": item.headers.get("Content-Type"),
                    "retry_after": item.headers.get("Retry-After"),
                }
                for item in response.history
            ]

            self.traces.append(
                RequestTrace(
                    requested_url=str(url),
                    status_code=response.status_code,
                    final_url=str(response.url),
                    history=history,
                    content_type=response.headers.get("Content-Type"),
                    retry_after=response.headers.get("Retry-After"),
                    location=response.headers.get("Location"),
                    content_length_header=response.headers.get("Content-Length"),
                    body_length=len(response.content),
                    body_prefix=short_text(response),
                    elapsed_seconds=round(elapsed, 3),
                )
            )

            return response

        except Exception as exc:
            elapsed = time.perf_counter() - started

            self.traces.append(
                RequestTrace(
                    requested_url=str(url),
                    status_code=None,
                    final_url=None,
                    history=[],
                    content_type=None,
                    retry_after=None,
                    location=None,
                    content_length_header=None,
                    body_length=None,
                    body_prefix=None,
                    elapsed_seconds=round(elapsed, 3),
                    exception_type=type(exc).__name__,
                    exception_message=str(exc),
                )
            )

            raise

    def close(self) -> None:
        self.wrapped.close()

    def __getattr__(self, name: str) -> Any:
        return getattr(self.wrapped, name)


def run_probe(probe: dict[str, Any]) -> dict[str, Any]:
    base_session = build_session(None)
    session = TracingSession(base_session)

    started = time.perf_counter()

    result = None
    exception = None

    try:
        result = eli_scraper.find_eli(
            probe["doc_type"],
            probe["year"],
            probe["number"],
            session=session,
        )

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
            "traceback": traceback.format_exc(),
        }

    finally:
        session.close()

    elapsed = time.perf_counter() - started

    candidates = None

    try:
        candidates = list(
            eli_scraper._eli_candidates(
                probe["doc_type"]
            )
        )
    except Exception as exc:
        candidates = [
            f"<candidate-error:{type(exc).__name__}:{exc}>"
        ]

    return {
        **probe,
        "eli_candidates": candidates,
        "find_eli_result": result,
        "elapsed_seconds": round(elapsed, 3),
        "request_count": len(session.traces),
        "requests": [
            asdict(trace)
            for trace in session.traces
        ],
        "exception": exception,
    }


def main() -> int:
    print("=" * 120)
    print("P1-06W2 - TARGETED ELI NETWORK ANATOMY")
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH + V2 SEAL GATES")
    print("=" * 120)

    initial_hashes: dict[str, str] = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual
        passed = actual == expected

        print(f"{name} => {'PASS' if passed else 'FAIL'}")
        print("  SHA256:", actual)

        if not passed:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. TARGETED PROBES")
    print("=" * 120)

    results = []

    for index, probe in enumerate(PROBES, start=1):
        print()
        print("-" * 120)
        print(
            f"[{index}/{len(PROBES)}] {probe['celex']} "
            f"campaign={probe['campaign_status']}"
        )

        result = run_probe(probe)
        results.append(result)

        print("ELI candidates:", result["eli_candidates"])
        print("find_eli result:", result["find_eli_result"])
        print("Elapsed seconds:", result["elapsed_seconds"])
        print("Request count:", result["request_count"])

        for req_index, request in enumerate(
            result["requests"],
            start=1,
        ):
            print(
                f"  request[{req_index}] "
                f"status={request['status_code']} "
                f"requested={request['requested_url']}"
            )
            print(
                f"    final={request['final_url']} "
                f"content_type={request['content_type']} "
                f"retry_after={request['retry_after']} "
                f"elapsed={request['elapsed_seconds']}"
            )
            print(
                f"    history={json.dumps(request['history'], ensure_ascii=False)}"
            )
            print(
                f"    body_length={request['body_length']} "
                f"body_prefix={request['body_prefix']!r}"
            )

            if request["exception_type"]:
                print(
                    f"    exception={request['exception_type']}: "
                    f"{request['exception_message']}"
                )

        print(
            "Probe exception:",
            json.dumps(
                result["exception"],
                ensure_ascii=False,
            ),
        )

        if index != len(PROBES):
            # Small courtesy pause; not a retry policy and not a product change.
            time.sleep(1.0)

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    production_unchanged = (
        initial_hashes
        == final_hashes
        == EXPECTED_HASHES
    )

    previous_failures_now_resolve = [
        row["celex"]
        for row in results
        if (
            row["campaign_status"] == "ELI_NOT_FOUND"
            and row["find_eli_result"] is not None
        )
    ]

    previous_failures_still_fail = [
        row["celex"]
        for row in results
        if (
            row["campaign_status"] == "ELI_NOT_FOUND"
            and row["find_eli_result"] is None
        )
    ]

    control = next(
        row
        for row in results
        if row["celex"] == "32023R0313"
    )

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "four_probes_completed":
            len(results) == 4,

        "control_request_observed":
            control["request_count"] > 0,

        "failed_campaign_cases_request_observed":
            all(
                row["request_count"] > 0
                for row in results
                if row["campaign_status"] == "ELI_NOT_FOUND"
            ),

        "frozen_hashes_unchanged":
            production_unchanged,

        "production_code_unmodified":
            True,

        "downloads_not_started":
            True,

        "network_used":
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
        "purpose":
            (
                "Diagnose the abrupt W campaign transition from SUCCESS to "
                "ELI_NOT_FOUND using exact HTTP-level traces around find_eli(). "
                "No manifestations are downloaded and no product behavior is changed."
            ),
        "probes": results,
        "previous_failures_now_resolve":
            previous_failures_now_resolve,
        "previous_failures_still_fail":
            previous_failures_still_fail,
        "checks": checks,
        "failing_checks": failing,
        "overall_anatomy_green": not failing,
        "production_code_modified": False,
        "downloads_started": False,
        "network_used": True,
        "product_red_claimed": False,
        "decision":
            (
                "Evidence only. Classify transient service/rate-limit versus "
                "resolver defect from the observed HTTP traces before any patch."
            ),
        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": final_hashes,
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
    print("3. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(f"{name} => {'PASS' if passed else 'FAIL'}")

    print()
    print("=" * 120)
    print("4. RESULT")
    print("=" * 120)

    print("Failing checks:", failing)
    print(
        "Overall P1-06W2 targeted ELI network anatomy:",
        "GREEN" if not failing else "RED",
    )
    print(
        "Previous W failures now resolving:",
        previous_failures_now_resolve,
    )
    print(
        "Previous W failures still failing:",
        previous_failures_still_fail,
    )
    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )
    print("Production code modified:", False)
    print("Downloads started:", False)
    print("Network used:", True)
    print("Product RED claimed:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
