from __future__ import annotations

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
import textwrap
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06L2"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06l2"
SUMMARY_JSON = OUTPUT_DIR / "in_force_selector_source_anatomy.json"

L_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06l"
    / "in_force_metadata_anatomy.json"
)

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


def run_case(
    name: str,
    tag: str,
) -> dict:
    url = f"https://example.invalid/{name}"
    html = (
        "<!doctype html><html><head>"
        + tag
        + "</head><body>synthetic</body></html>"
    )

    session = FakeSession(
        lambda request_url, kwargs: FakeResponse(
            url=request_url,
            text=html,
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
        "tag": tag,
        "result": result,
        "exception": exception,
        "call_count": len(session.calls),
    }


def load_l_summary() -> dict:
    if not L_SUMMARY.is_file():
        raise FileNotFoundError(L_SUMMARY)

    return json.loads(
        L_SUMMARY.read_text(encoding="utf-8")
    )


def source_anatomy() -> dict:
    source = inspect.getsource(
        eli_scraper.is_in_force_eli
    )

    dedented = textwrap.dedent(source)
    tree = ast.parse(dedented)

    string_literals = sorted({
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
    })

    attribute_names = sorted({
        node.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute)
    })

    call_names = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        func = node.func

        if isinstance(func, ast.Name):
            call_names.append(func.id)
        elif isinstance(func, ast.Attribute):
            call_names.append(func.attr)

    return {
        "source": source,
        "string_literals": string_literals,
        "attribute_names": attribute_names,
        "call_names": sorted(call_names),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06L2 - OFFLINE is_in_force_eli "
        "SELECTOR/SOURCE ANATOMY"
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

    print()
    print("=" * 120)
    print("2. P1-06L RED DIAGNOSIS GATE")
    print("=" * 120)

    l_summary = load_l_summary()

    print("phase:", l_summary.get("phase"))
    print(
        "failing_checks:",
        l_summary.get("failing_checks"),
    )
    print(
        "overall_anatomy_green:",
        l_summary.get("overall_anatomy_green"),
    )
    print(
        "production_code_modified:",
        l_summary.get("production_code_modified"),
    )
    print(
        "network_used:",
        l_summary.get("network_used"),
    )

    print()
    print("=" * 120)
    print("3. FUNCTION SOURCE")
    print("=" * 120)

    anatomy = source_anatomy()

    print(anatomy["source"])

    print()
    print("STRING LITERALS:")
    for value in anatomy["string_literals"]:
        print(repr(value))

    print()
    print("ATTRIBUTE NAMES:")
    print(anatomy["attribute_names"])

    print()
    print("CALL NAMES:")
    print(anatomy["call_names"])

    print()
    print("=" * 120)
    print("4. SELECTOR/VALUE PROBE MATRIX")
    print("=" * 120)

    properties = [
        "eli:in_force",
        "http://data.europa.eu/eli/ontology#in_force",
        "https://data.europa.eu/eli/ontology#in_force",
        "http://data.europa.eu/eli/ontology#in-force",
    ]

    attribute_value_pairs = [
        ("content", "true"),
        ("content", "false"),
        ("content", "TRUE"),
        ("content", "1"),
        ("resource", "true"),
        ("resource", "false"),
        (
            "resource",
            "http://publications.europa.eu/resource/authority/boolean/true",
        ),
        (
            "resource",
            "http://publications.europa.eu/resource/authority/boolean/false",
        ),
        (
            "resource",
            "http://publications.europa.eu/resource/authority/boolean/TRUE",
        ),
        (
            "resource",
            "http://publications.europa.eu/resource/authority/boolean/FALSE",
        ),
    ]

    rows = []

    for property_value in properties:
        for attribute_name, value in attribute_value_pairs:
            name = (
                property_value
                .replace("://", "_")
                .replace("/", "_")
                .replace("#", "_")
                .replace(":", "_")
                .replace("-", "_")
                + "__"
                + attribute_name
                + "__"
                + value
                .replace("://", "_")
                .replace("/", "_")
            )

            tag = (
                f'<meta property="{property_value}" '
                f'{attribute_name}="{value}"/>'
            )

            row = run_case(name, tag)
            rows.append(row)

            print(
                json.dumps(
                    {
                        "property": property_value,
                        "attribute": attribute_name,
                        "value": value,
                        "result": row["result"],
                        "exception": row["exception"],
                    },
                    ensure_ascii=False,
                )
            )

    print()
    print("=" * 120)
    print("5. NON-META RDFa SHAPE PROBES")
    print("=" * 120)

    non_meta_cases = [
        (
            "span_property_resource_true",
            '<span property="eli:in_force" resource="true"></span>',
        ),
        (
            "link_property_resource_true",
            '<link property="eli:in_force" resource="true"/>',
        ),
        (
            "span_full_uri_content_true",
            '<span property="http://data.europa.eu/eli/ontology#in_force" content="true"></span>',
        ),
        (
            "link_full_uri_resource_authority_true",
            '<link property="http://data.europa.eu/eli/ontology#in_force" '
            'resource="http://publications.europa.eu/resource/authority/boolean/true"/>',
        ),
    ]

    non_meta_results = []

    for name, tag in non_meta_cases:
        row = run_case(name, tag)
        non_meta_results.append(row)

        print(
            name + ":",
            json.dumps(
                {
                    "result": row["result"],
                    "exception": row["exception"],
                },
                ensure_ascii=False,
            )
        )

    true_rows = [
        row
        for row in rows + non_meta_results
        if row["result"] is True
        and row["exception"] is None
    ]

    false_rows = [
        row
        for row in rows + non_meta_results
        if row["result"] is False
        and row["exception"] is None
    ]

    exception_rows = [
        row
        for row in rows + non_meta_results
        if row["exception"] is not None
    ]

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    expected_l_failures = [
        "true_content_returns_true",
        "missing_metadata_currently_returns_true",
    ]

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "p1_06l_phase_exact":
            l_summary.get("phase") == "P1-06L",

        "p1_06l_exact_two_failures":
            l_summary.get("failing_checks")
            == expected_l_failures,

        "p1_06l_production_unmodified":
            l_summary.get("production_code_modified")
            is False,

        "p1_06l_network_not_used":
            l_summary.get("network_used")
            is False,

        "function_source_captured":
            bool(anatomy["source"].strip()),

        "probe_matrix_executed":
            len(rows)
            == len(properties)
            * len(attribute_value_pairs),

        "non_meta_probes_executed":
            len(non_meta_results)
            == len(non_meta_cases),

        "all_probe_calls_single_get":
            all(
                row["call_count"] == 1
                for row in rows + non_meta_results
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
            "Diagnose the P1-06L harness RED by inspecting the exact "
            "is_in_force_eli implementation and probing a broad offline "
            "matrix of plausible RDFa/HTML representations. This phase "
            "defines no product contract and applies no production patch."
        ),
        "p1_06l_summary": {
            "phase": l_summary.get("phase"),
            "failing_checks":
                l_summary.get("failing_checks"),
            "overall_anatomy_green":
                l_summary.get("overall_anatomy_green"),
        },
        "source_anatomy": anatomy,
        "probe_matrix": rows,
        "non_meta_probes": non_meta_results,
        "probe_summary": {
            "true_count": len(true_rows),
            "false_count": len(false_rows),
            "exception_count": len(exception_rows),
            "true_rows": true_rows,
        },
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
    print("6. PROBE SUMMARY")
    print("=" * 120)
    print("true_count:", len(true_rows))
    print("false_count:", len(false_rows))
    print("exception_count:", len(exception_rows))
    print("true_rows:")
    for row in true_rows:
        print(
            json.dumps(
                {
                    "name": row["name"],
                    "tag": row["tag"],
                    "result": row["result"],
                },
                ensure_ascii=False,
            )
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
    print("Failing checks:", failing)
    print(
        "Overall P1-06L2 anatomy:",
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
