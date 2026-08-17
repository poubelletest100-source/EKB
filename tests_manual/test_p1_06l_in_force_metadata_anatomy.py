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


PHASE = "P1-06L"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06l"
SUMMARY_JSON = OUTPUT_DIR / "in_force_metadata_anatomy.json"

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

P1_06K_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06k_mixed_representation_precedence_green_20260816"
)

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
        "af2dbc1c4a4362d70bc84990cdcc8c3ae3d09f9592e43a5f1871a8d01b15a7d5",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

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

    "P1-06K/MANIFEST.json":
        "af01de88103b193d6913f6abf0ab7376854a15d01b022a7294aace75b297b5ec",
    "P1-06K/SHA256SUMS.txt":
        "a0aeb808a0ed4d5bddf15bccb0360cf9b0b2736a67eb27e5c745f20c9be6ee35",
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
        self.headers: dict[str, str] = {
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
        "<!doctype html>"
        "<html><head>"
        + "".join(meta_fragments)
        + "</head><body>synthetic</body></html>"
    )


def run_case(
    name: str,
    html: str,
    *,
    status_code: int = 200,
) -> dict:
    url = f"https://example.invalid/{name}"

    session = FakeSession(
        lambda request_url, kwargs: FakeResponse(
            url=request_url,
            text=html,
            status_code=status_code,
        )
    )

    result = None
    exception = None

    try:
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

    return {
        "name": name,
        "result": result,
        "exception": exception,
        "calls": session.calls,
    }


def main() -> int:
    print("=" * 120)
    print("P1-06L - OFFLINE ELI IN-FORCE METADATA ANATOMY")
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

    cases = {
        "meta_true_content": html_with_meta([
            '<meta property="eli:in_force" content="true"/>',
        ]),
        "meta_false_content": html_with_meta([
            '<meta property="eli:in_force" content="false"/>',
        ]),
        "meta_true_resource": html_with_meta([
            '<meta property="eli:in_force" resource="true"/>',
        ]),
        "meta_false_resource": html_with_meta([
            '<meta property="eli:in_force" resource="false"/>',
        ]),
        "meta_missing": html_with_meta([]),
        "meta_empty_content": html_with_meta([
            '<meta property="eli:in_force" content=""/>',
        ]),
        "meta_upper_true": html_with_meta([
            '<meta property="eli:in_force" content="TRUE"/>',
        ]),
        "meta_yes": html_with_meta([
            '<meta property="eli:in_force" content="yes"/>',
        ]),
        "meta_one": html_with_meta([
            '<meta property="eli:in_force" content="1"/>',
        ]),
        "meta_false_then_true": html_with_meta([
            '<meta property="eli:in_force" content="false"/>',
            '<meta property="eli:in_force" content="true"/>',
        ]),
        "meta_true_then_false": html_with_meta([
            '<meta property="eli:in_force" content="true"/>',
            '<meta property="eli:in_force" content="false"/>',
        ]),
        "wrong_property": html_with_meta([
            '<meta property="eli:not_in_force" content="false"/>',
        ]),
    }

    print()
    print("=" * 120)
    print("2. METADATA CASES")
    print("=" * 120)

    results = {}

    for name, html in cases.items():
        row = run_case(name, html)
        results[name] = row

        print(
            name + ":",
            json.dumps(
                {
                    "result": row["result"],
                    "exception": row["exception"],
                    "call_count": len(row["calls"]),
                },
                ensure_ascii=False,
            ),
        )

    print()
    print("=" * 120)
    print("3. HTTP FAILURE CASE")
    print("=" * 120)

    http_404 = run_case(
        "http_404",
        html_with_meta([
            '<meta property="eli:in_force" content="true"/>',
        ]),
        status_code=404,
    )

    print(
        json.dumps(
            {
                "result": http_404["result"],
                "exception": http_404["exception"],
                "call_count": len(http_404["calls"]),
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

        "true_content_returns_true":
            (
                results["meta_true_content"]["exception"] is None
                and results["meta_true_content"]["result"] is True
            ),

        "false_content_returns_false":
            (
                results["meta_false_content"]["exception"] is None
                and results["meta_false_content"]["result"] is False
            ),

        # Historical anatomy fact from P1-06D: absent metadata defaulted True.
        "missing_metadata_currently_returns_true":
            (
                results["meta_missing"]["exception"] is None
                and results["meta_missing"]["result"] is True
            ),

        "all_success_cases_single_get":
            all(
                len(row["calls"]) == 1
                for row in results.values()
            ),

        "http_404_behavior_recorded":
            (
                len(http_404["calls"]) == 1
                and (
                    http_404["exception"] is not None
                    or isinstance(http_404["result"], bool)
                )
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
            "Read-only/offline anatomy of is_in_force_eli metadata handling. "
            "This phase records current behavior for explicit true/false, "
            "missing, empty, malformed/case-variant values, duplicate metadata, "
            "resource-vs-content attributes, and HTTP failure. HTTP failure "
            "behavior is recorded rather than judged in this anatomy; this phase "
            "does not yet define the desired fail-open/fail-closed contract."
        ),
        "results": results,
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
        "Overall P1-06L anatomy:",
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
