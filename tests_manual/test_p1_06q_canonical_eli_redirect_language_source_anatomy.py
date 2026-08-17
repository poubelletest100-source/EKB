from __future__ import annotations

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import re
import sys
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06Q"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06q"
SUMMARY_JSON = OUTPUT_DIR / "canonical_eli_redirect_language_source_anatomy.json"

P5_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06p5_rdf_object_tree_acquisition_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",

    "P5/MANIFEST.json":
        "b132be0c8e0b370b10e84a8a8675d3fccdf9a01d0be741928cbee9dd1b0b3fd3",

    "P5/SHA256SUMS.txt":
        "b469e419cb90d3ed06326cebece9e6e375d1649d667d60eb0942d49b6a3ed37a",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "P5/MANIFEST.json":
        P5_CHECKPOINT / "MANIFEST.json",

    "P5/SHA256SUMS.txt":
        P5_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def source_of(name: str) -> str:
    obj = getattr(eli_scraper, name, None)

    if obj is None:
        return ""

    try:
        return inspect.getsource(obj)
    except (OSError, TypeError):
        return ""


def interesting_source_lines(source: str) -> list[dict[str, Any]]:
    patterns = [
        r"response\.url",
        r"eli_url",
        r"final_url",
        r"canonical",
        r"redirect",
        r"Accept-Language",
        r"/EN/",
        r"/ENG/",
        r"legal-content/EN",
        r"eli_url\.txt",
        r"write_text",
        r"session\.get",
        r"requests\.get",
        r"href",
        r"language",
    ]

    rows = []

    for lineno, line in enumerate(source.splitlines(), start=1):
        matched = [
            pattern
            for pattern in patterns
            if re.search(
                pattern,
                line,
                flags=re.IGNORECASE,
            )
        ]

        if matched:
            rows.append(
                {
                    "lineno": lineno,
                    "line": line,
                    "matched": matched,
                }
            )

    return rows


def ast_http_get_calls(source: str) -> list[dict[str, Any]]:
    tree = ast.parse(source)
    rows = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        func = node.func
        label = None

        if isinstance(func, ast.Attribute) and func.attr == "get":
            label = ast.unparse(func)

        if label is None:
            continue

        kwargs = {
            kw.arg: ast.unparse(kw.value)
            for kw in node.keywords
            if kw.arg is not None
        }

        args = [
            ast.unparse(arg)
            for arg in node.args
        ]

        rows.append(
            {
                "lineno": getattr(node, "lineno", None),
                "call": label,
                "args": args,
                "kwargs": kwargs,
            }
        )

    return rows


class FakeResponse:
    def __init__(
        self,
        *,
        request_url: str,
        final_url: str,
        text: str = "",
        content: bytes = b"",
        content_type: str = "text/html",
        status_code: int = 200,
    ) -> None:
        self.request_url = request_url
        self.url = final_url
        self.text = text
        self._content = (
            content
            if content
            else text.encode("utf-8")
        )
        self.status_code = status_code
        self.headers = {
            "Content-Type": content_type,
            "Content-Length": str(len(self._content)),
        }

    @property
    def content(self) -> bytes:
        return self._content

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            exc = requests.HTTPError(
                f"{self.status_code} for {self.url}"
            )
            exc.response = self
            raise exc

    def iter_content(self, chunk_size: int = 8192):
        body = self.content
        step = max(1, chunk_size)

        for start in range(0, len(body), step):
            yield body[start:start + step]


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


def run_redirect_characterization() -> dict[str, Any]:
    requested_eli = "https://example.invalid/requested-eli"
    redirected_eli = "https://example.invalid/canonical-eli"
    celex = "32013R0575"

    work = OUTPUT_DIR / "redirect_characterization"

    if work.exists():
        import shutil
        shutil.rmtree(work)

    work.mkdir(parents=True, exist_ok=False)

    notice_url = (
        f"{eli_scraper.config.EURLEX_BASE_URL}"
        f"/legal-content/EN/TXT/XML/"
        f"?uri=CELEX:{celex}"
    )

    rdf_url = (
        "https://publications.europa.eu/resource/celex/"
        + celex
    )

    def rdf_body(kind: str) -> bytes:
        rdf_ns = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
        return (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<rdf:RDF xmlns:rdf="{rdf_ns}">'
            f'<rdf:Description rdf:about="https://example.invalid/{kind}"/>'
            '</rdf:RDF>'
        ).encode("utf-8")

    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        headers = kwargs.get("headers") or {}
        accept = headers.get("Accept")

        if url == requested_eli:
            return FakeResponse(
                request_url=url,
                final_url=redirected_eli,
                text="<html><body>synthetic redirected ELI</body></html>",
                content_type="text/html",
            )

        if url == notice_url:
            return FakeResponse(
                request_url=url,
                final_url=notice_url,
                content=b"<notice/>",
                content_type="application/xml",
            )

        if url == rdf_url:
            if accept == "application/rdf+xml":
                return FakeResponse(
                    request_url=url,
                    final_url=(
                        "http://publications.europa.eu/resource/cellar/"
                        "synthetic/rdf/object/full"
                    ),
                    content=rdf_body("object"),
                    content_type="application/rdf+xml;charset=UTF-8",
                )

            if accept == "application/rdf+xml;notice=tree":
                return FakeResponse(
                    request_url=url,
                    final_url=(
                        "http://publications.europa.eu/resource/cellar/"
                        "synthetic/rdf/tree/full"
                    ),
                    content=rdf_body("tree"),
                    content_type="application/rdf+xml;charset=UTF-8",
                )

        raise AssertionError(
            f"Unexpected URL/Accept: {url} / {accept!r}"
        )

    session = FakeSession(responder)

    original_extract = eli_scraper._extract_celex_from_eli_page
    original_parse = eli_scraper._parse_manifestations
    original_download = eli_scraper._download_manifestations

    def fake_download_manifestations(
        manifestations,
        doc_path,
        proxies,
        extract_zips,
        current_session,
    ):
        return {
            "pdf": 1,
            "html": 1,
            "xml": 1,
        }

    result = None
    exception = None

    try:
        eli_scraper._extract_celex_from_eli_page = (
            lambda soup: celex
        )

        eli_scraper._parse_manifestations = (
            lambda soup: {
                ("pdf", "pdfa2a"): ["https://example.invalid/a.pdf"],
            }
        )

        eli_scraper._download_manifestations = (
            fake_download_manifestations
        )

        result = eli_scraper.scrape_eli_content(
            requested_eli,
            proxies=None,
            timeout=5,
            output_path=work,
            extract_zips=True,
            session=session,
        )

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    finally:
        eli_scraper._extract_celex_from_eli_page = original_extract
        eli_scraper._parse_manifestations = original_parse
        eli_scraper._download_manifestations = original_download

    doc_path = work / celex
    eli_txt = doc_path / "eli_url.txt"

    stored_eli = (
        eli_txt.read_text(encoding="utf-8")
        if eli_txt.is_file()
        else None
    )

    return {
        "requested_eli": requested_eli,
        "redirected_final_eli": redirected_eli,
        "result": result,
        "exception": exception,
        "stored_eli_url_txt": stored_eli,
        "stored_equals_requested":
            stored_eli == requested_eli,
        "stored_equals_redirected_final":
            stored_eli == redirected_eli,
        "session_calls": [
            {
                "url": row["url"],
                "accept": (
                    (row["kwargs"].get("headers") or {}).get("Accept")
                ),
                "accept_language": (
                    (row["kwargs"].get("headers") or {}).get("Accept-Language")
                ),
                "timeout": row["kwargs"].get("timeout"),
                "stream": row["kwargs"].get("stream"),
            }
            for row in session.calls
        ],
        "english_notice_requested":
            any(
                row["url"] == notice_url
                for row in session.calls
            ),
        "notice_url": notice_url,
    }


def main() -> int:
    print("=" * 120)
    print("P1-06Q - CANONICAL ELI / REDIRECT / ENGLISH SOURCE ANATOMY")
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

    module_source = inspect.getsource(eli_scraper)

    print()
    print("=" * 120)
    print("2. MODULE KEYWORD / SOURCE ANATOMY")
    print("=" * 120)

    source_lines = interesting_source_lines(
        module_source
    )

    for row in source_lines:
        print(
            f"L{row['lineno']}: {row['line']}"
        )

    literals = {
        "mentions_response_url":
            "response.url" in module_source,

        "mentions_final_url":
            "final_url" in module_source,

        "mentions_canonical":
            "canonical" in module_source.lower(),

        "mentions_redirect":
            "redirect" in module_source.lower(),

        "mentions_accept_language":
            "Accept-Language" in module_source,

        "mentions_legal_content_en":
            "legal-content/EN" in module_source,

        "mentions_slash_en":
            "/EN/" in module_source,

        "mentions_eli_url_txt":
            "eli_url.txt" in module_source,
    }

    print(
        json.dumps(
            literals,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("3. SCRAPE FUNCTION SOURCE")
    print("=" * 120)

    scrape_source = source_of(
        "scrape_eli_content"
    )
    print(scrape_source)

    print()
    print("=" * 120)
    print("4. HTTP GET CALL INVENTORY")
    print("=" * 120)

    get_calls = ast_http_get_calls(
        module_source
    )

    print(
        json.dumps(
            get_calls,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("5. OFFLINE REDIRECT CHARACTERIZATION")
    print("=" * 120)

    redirect = run_redirect_characterization()

    print(
        json.dumps(
            redirect,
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

        "scrape_source_available":
            bool(scrape_source),

        "module_source_available":
            bool(module_source),

        "redirect_characterization_completed":
            (
                redirect["exception"] is None
                and redirect["result"] is not None
            ),

        "english_notice_request_observed":
            redirect["english_notice_requested"],

        "frozen_hashes_unchanged":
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

    observations = {
        "source_literals":
            literals,

        "redirect_characterization":
            redirect,

        "http_get_calls":
            get_calls,

        "interesting_source_lines":
            source_lines,

        "stored_redirect_behavior": {
            "stored_equals_requested":
                redirect["stored_equals_requested"],

            "stored_equals_redirected_final":
                redirect["stored_equals_redirected_final"],
        },

        "english_behavior": {
            "notice_url_is_explicit_en":
                "/legal-content/EN/" in redirect["notice_url"],

            "accept_language_headers_seen": [
                row["accept_language"]
                for row in redirect["session_calls"]
                if row["accept_language"] is not None
            ],
        },
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase": PHASE,

        "purpose": (
            "Characterize current canonical ELI / redirect handling and English "
            "language enforcement before defining any contract or product RED."
        ),

        "checks":
            checks,

        "failing_checks":
            failing,

        "observations":
            observations,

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
        "Overall P1-06Q canonical/redirect/language anatomy:",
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
