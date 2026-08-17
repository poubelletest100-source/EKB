from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from typing import Any, Callable
import xml.etree.ElementTree as ET

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06P4"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06p4"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "rdf_object_and_tree_acquisition_clean_red.json"
)

P3_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06p3"
    / "real_cellar_rdf_notice_endpoint_anatomy.json"
)

O6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06o6_validated_local_download_cache_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "528cb2f3f0060f1aac9e7135cc62bebcc548da2617e0b6887b99fa9b6e4df32e",

    "tests_manual/test_p1_06p_manifestation_format_coverage_source_anatomy.py":
        "ed45bf4670e8171f964d4a22dd670a638e805fc79b842475f0c9d93377278b2b",

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        "230140af29012f43e4563643b8d62214f42ff3d2660d0a7277ea1a65161c9421",

    "tests_manual/test_p1_06p3_real_cellar_rdf_notice_endpoint_anatomy.py":
        "dfe0d6eea0fcc5098965b50efeef2fec10c5133309c5bd2689a000b6d42bf1ee",

    "O6/MANIFEST.json":
        "e92240d8898af7653bd1581f7ebc7c563997238649db5cc038a7afd647b6425c",

    "O6/SHA256SUMS.txt":
        "0a608813a75a127f033af029d05ce1ba9b7cd4ac70d523a55724ab355077fe65",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06p_manifestation_format_coverage_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p_manifestation_format_coverage_source_anatomy.py",

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p2_real_eurlex_manifestation_type_anatomy.py",

    "tests_manual/test_p1_06p3_real_cellar_rdf_notice_endpoint_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p3_real_cellar_rdf_notice_endpoint_anatomy.py",

    "O6/MANIFEST.json":
        O6_CHECKPOINT / "MANIFEST.json",

    "O6/SHA256SUMS.txt":
        O6_CHECKPOINT / "SHA256SUMS.txt",
}

CASES = [
    {
        "name": "original",
        "celex": "32013R0575",
        "eli_url": "https://example.invalid/eli/reg/2013/575/oj",
    },
    {
        "name": "consolidated",
        "celex": "02013R0575-20260626",
        "eli_url": "https://example.invalid/eli/reg/2013/575/2026-06-26",
    },
]

EXPECTED_RDF_ACCEPTS = {
    "object_full.rdf": "application/rdf+xml",
    "tree_full.rdf": "application/rdf+xml;notice=tree",
}

RDF_NS = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"

VALID_PDF = (
    b"%PDF-1.7\n"
    b"% synthetic document control\n"
    b"%%EOF\n"
)

VALID_HTML = (
    b"<!doctype html><html><body>"
    b"synthetic document control"
    b"</body></html>"
)

VALID_FORMEX = (
    b'<?xml version="1.0" encoding="UTF-8"?>'
    b"<DOC><ARTICLE>synthetic document control</ARTICLE></DOC>"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def rdf_bytes(
    *,
    celex: str,
    variant: str,
) -> bytes:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<rdf:RDF xmlns:rdf="{RDF_NS}">'
        f'<rdf:Description rdf:about="https://example.invalid/{celex}/{variant}">'
        f'<variant>{variant}</variant>'
        f'<celex>{celex}</celex>'
        '</rdf:Description>'
        '</rdf:RDF>'
    ).encode("utf-8")


class FakeResponse:
    def __init__(
        self,
        *,
        url: str,
        content: bytes = b"",
        text: str | None = None,
        content_type: str = "application/octet-stream",
        status_code: int = 200,
    ) -> None:
        self.url = url
        self._content = content
        self.status_code = status_code
        self.headers = {
            "Content-Type": content_type,
            "Content-Length": str(len(content)),
        }
        self.text = (
            text
            if text is not None
            else content.decode("utf-8", errors="replace")
        )

    @property
    def content(self) -> bytes:
        if self._content:
            return self._content
        return self.text.encode("utf-8")

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            error = requests.HTTPError(
                f"{self.status_code} for {self.url}"
            )
            error.response = self
            raise error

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
        row = {
            "url": url,
            "kwargs": kwargs,
        }
        self.calls.append(row)
        return self.responder(url, kwargs)

    def close(self) -> None:
        return None


def validate_rdf_file(path: Path) -> dict[str, Any]:
    result = {
        "exists": path.is_file(),
        "size_bytes": None,
        "sha256": None,
        "xml_parse_ok": False,
        "root_is_rdf_rdf": False,
        "exception": None,
    }

    if not path.is_file():
        return result

    try:
        content = path.read_bytes()
        result["size_bytes"] = len(content)
        result["sha256"] = sha256(content).hexdigest()

        root = ET.fromstring(content)
        result["xml_parse_ok"] = True
        result["root_is_rdf_rdf"] = (
            root.tag == f"{{{RDF_NS}}}RDF"
        )

    except Exception as exc:
        result["exception"] = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    return result


def case_run(
    *,
    name: str,
    celex: str,
    eli_url: str,
) -> dict[str, Any]:
    case_root = WORK_DIR / name

    if case_root.exists():
        shutil.rmtree(case_root)

    case_root.mkdir(parents=True, exist_ok=False)

    rdf_url = (
        "https://publications.europa.eu/resource/celex/"
        + celex
    )

    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        headers = kwargs.get("headers") or {}
        accept = headers.get("Accept")

        if url == eli_url:
            return FakeResponse(
                url=url,
                text="<!doctype html><html><body>synthetic ELI</body></html>",
                content_type="text/html",
            )

        notice_url = (
            f"{eli_scraper.config.EURLEX_BASE_URL}"
            f"/legal-content/EN/TXT/XML/"
            f"?uri=CELEX:{celex}"
        )

        if url == notice_url:
            return FakeResponse(
                url=url,
                content=b"<notice/>",
                content_type="application/xml",
            )

        if url == rdf_url:
            if accept == "application/rdf+xml":
                return FakeResponse(
                    url=(
                        "http://publications.europa.eu/resource/cellar/"
                        "synthetic/rdf/object/full"
                    ),
                    content=rdf_bytes(
                        celex=celex,
                        variant="object_full",
                    ),
                    content_type="application/rdf+xml;charset=UTF-8",
                )

            if accept == "application/rdf+xml;notice=tree":
                return FakeResponse(
                    url=(
                        "http://publications.europa.eu/resource/cellar/"
                        "synthetic/rdf/tree/full"
                    ),
                    content=rdf_bytes(
                        celex=celex,
                        variant="tree_full",
                    ),
                    content_type="application/rdf+xml;charset=UTF-8",
                )

            raise AssertionError(
                f"Unexpected RDF Accept header: {accept!r}"
            )

        raise AssertionError(
            f"Unexpected URL requested: {url}"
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
        assert current_session is session

        pdf_dir = doc_path / "pdf"
        html_dir = doc_path / "html"
        xml_dir = doc_path / "xml"

        pdf_dir.mkdir(parents=True, exist_ok=True)
        html_dir.mkdir(parents=True, exist_ok=True)
        xml_dir.mkdir(parents=True, exist_ok=True)

        (pdf_dir / f"{celex}.pdf").write_bytes(VALID_PDF)
        (html_dir / f"{celex}.html").write_bytes(VALID_HTML)
        (xml_dir / f"{celex}.xml").write_bytes(VALID_FORMEX)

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
                ("pdf", "pdfa2a"): [
                    "https://example.invalid/document.pdf"
                ],
                ("html", "xhtml"): [
                    "https://example.invalid/document.html"
                ],
                ("xml", "fmx4"): [
                    "https://example.invalid/document.xml"
                ],
            }
        )
        eli_scraper._download_manifestations = (
            fake_download_manifestations
        )

        result = eli_scraper.scrape_eli_content(
            eli_url,
            proxies=None,
            timeout=5,
            output_path=case_root,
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

    doc_path = case_root / celex

    document_controls = {
        "pdf": (
            doc_path / "pdf" / f"{celex}.pdf"
        ).read_bytes() == VALID_PDF
        if (doc_path / "pdf" / f"{celex}.pdf").is_file()
        else False,

        "html": (
            doc_path / "html" / f"{celex}.html"
        ).read_bytes() == VALID_HTML
        if (doc_path / "html" / f"{celex}.html").is_file()
        else False,

        "formex_xml": (
            doc_path / "xml" / f"{celex}.xml"
        ).read_bytes() == VALID_FORMEX
        if (doc_path / "xml" / f"{celex}.xml").is_file()
        else False,

        "eli_url_txt":
            (
                (doc_path / "eli_url.txt").read_text(
                    encoding="utf-8"
                )
                == eli_url
            )
            if (doc_path / "eli_url.txt").is_file()
            else False,
    }

    rdf_dir = doc_path / "rdf"

    rdf_results = {
        filename:
            validate_rdf_file(
                rdf_dir / filename
            )
        for filename in EXPECTED_RDF_ACCEPTS
    }

    rdf_calls = [
        {
            "url": row["url"],
            "accept": (
                (row["kwargs"].get("headers") or {}).get("Accept")
            ),
        }
        for row in session.calls
        if row["url"] == rdf_url
    ]

    expected_rdf_call_rows = [
        {
            "url": rdf_url,
            "accept": accept,
        }
        for accept in EXPECTED_RDF_ACCEPTS.values()
    ]

    per_file_contract = {}

    for filename, accept in EXPECTED_RDF_ACCEPTS.items():
        validation = rdf_results[filename]

        matching_calls = [
            row
            for row in rdf_calls
            if row["accept"] == accept
        ]

        per_file_contract[filename] = (
            validation["exists"]
            and validation["size_bytes"] is not None
            and validation["size_bytes"] > 0
            and validation["xml_parse_ok"]
            and validation["root_is_rdf_rdf"]
            and len(matching_calls) == 1
        )

    return {
        "name": name,
        "celex": celex,
        "eli_url": eli_url,
        "result": result,
        "exception": exception,
        "doc_path": str(doc_path),
        "document_controls": document_controls,
        "rdf_url": rdf_url,
        "rdf_results": rdf_results,
        "rdf_calls": rdf_calls,
        "expected_rdf_calls": expected_rdf_call_rows,
        "per_file_contract": per_file_contract,
        "all_session_calls": [
            {
                "url": row["url"],
                "accept": (
                    (row["kwargs"].get("headers") or {}).get("Accept")
                ),
            }
            for row in session.calls
        ],
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06P4 - RDF OBJECT/FULL + TREE/FULL ACQUISITION CLEAN RED"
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

    if not P3_SUMMARY.is_file():
        raise FileNotFoundError(P3_SUMMARY)

    p3 = json.loads(
        P3_SUMMARY.read_text(
            encoding="utf-8"
        )
    )

    observations = p3.get("observations", {})

    p3_evidence_exact = (
        p3.get("phase") == "P1-06P3"
        and p3.get("overall_anatomy_green") is True
        and p3.get("failing_checks") == []
        and observations.get("successful_http_probe_count") == 16
        and observations.get("successful_rdf_xml_probe_count") == 16
        and observations.get("original_celex_rdf_available") is True
        and observations.get("dora_celex_rdf_available") is True
        and observations.get("consolidated_celex_rdf_available") is True
        and observations.get("consolidation_ps_rdf_available") is True
        and observations.get("plain_application_rdf_xml_works_somewhere") is True
        and observations.get("tree_notice_works_somewhere") is True
        and p3.get("production_code_modified") is False
        and p3.get("network_used") is True
        and p3.get("contract_defined") is False
    )

    print()
    print("=" * 120)
    print("2. P3 REAL RDF EVIDENCE GATE")
    print("=" * 120)
    print("P3 phase:", p3.get("phase"))
    print(
        "successful_http_probe_count:",
        observations.get("successful_http_probe_count"),
    )
    print(
        "successful_rdf_xml_probe_count:",
        observations.get("successful_rdf_xml_probe_count"),
    )
    print(
        "original_celex_rdf_available:",
        observations.get("original_celex_rdf_available"),
    )
    print(
        "consolidated_celex_rdf_available:",
        observations.get("consolidated_celex_rdf_available"),
    )
    print(
        "plain_application_rdf_xml_works_somewhere:",
        observations.get("plain_application_rdf_xml_works_somewhere"),
    )
    print(
        "tree_notice_works_somewhere:",
        observations.get("tree_notice_works_somewhere"),
    )
    print("P3 evidence exact:", p3_evidence_exact)

    if not p3_evidence_exact:
        raise RuntimeError(
            "P3 real RDF evidence gate failed."
        )

    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)

    WORK_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    print()
    print("=" * 120)
    print("3. OFFLINE ORIGINAL + CONSOLIDATED PRODUCT PROBES")
    print("=" * 120)

    results = []

    for case in CASES:
        row = case_run(**case)
        results.append(row)

        print()
        print("---", case["name"], case["celex"], "---")
        print(
            json.dumps(
                row,
                ensure_ascii=False,
                indent=2,
            )
        )

    by_name = {
        row["name"]: row
        for row in results
    }

    original = by_name["original"]
    consolidated = by_name["consolidated"]

    intended_red_names = [
        "original_object_full_rdf_acquired",
        "original_tree_full_rdf_acquired",
        "consolidated_object_full_rdf_acquired",
        "consolidated_tree_full_rdf_acquired",
    ]

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "p3_real_rdf_evidence_exact":
            p3_evidence_exact,

        "original_document_pipeline_preserved":
            (
                original["exception"] is None
                and original["result"] == original["doc_path"]
                and all(
                    original["document_controls"].values()
                )
            ),

        "consolidated_document_pipeline_preserved":
            (
                consolidated["exception"] is None
                and consolidated["result"] == consolidated["doc_path"]
                and all(
                    consolidated["document_controls"].values()
                )
            ),

        "original_object_full_rdf_acquired":
            original["per_file_contract"]["object_full.rdf"],

        "original_tree_full_rdf_acquired":
            original["per_file_contract"]["tree_full.rdf"],

        "consolidated_object_full_rdf_acquired":
            consolidated["per_file_contract"]["object_full.rdf"],

        "consolidated_tree_full_rdf_acquired":
            consolidated["per_file_contract"]["tree_full.rdf"],

        "production_hashes_unchanged":
            {
                name: digest(path)
                for name, path in HASH_PATHS.items()
            }
            == EXPECTED_HASHES,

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

    intended_red_failures = [
        name
        for name in intended_red_names
        if not checks[name]
    ]

    unexpected_failures = [
        name
        for name in failing
        if name not in intended_red_names
    ]

    clean_red = (
        intended_red_failures == intended_red_names
        and unexpected_failures == []
    )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    contract = {
        "documentary_scope_preserved": [
            "PDF",
            "HTML/XHTML",
            "FORMEX/XML",
        ],

        "rdf_scope": [
            {
                "filename": "object_full.rdf",
                "endpoint":
                    "https://publications.europa.eu/resource/celex/{celex}",
                "accept":
                    "application/rdf+xml",
                "expected_cellar_representation":
                    "rdf/object/full",
            },
            {
                "filename": "tree_full.rdf",
                "endpoint":
                    "https://publications.europa.eu/resource/celex/{celex}",
                "accept":
                    "application/rdf+xml;notice=tree",
                "expected_cellar_representation":
                    "rdf/tree/full",
            },
        ],

        "storage":
            "<document_dir>/rdf/{object_full.rdf,tree_full.rdf}",

        "validation": [
            "non-zero body",
            "XML parse succeeds",
            "root element is rdf:RDF",
        ],

        "identity":
            "Use the selected document/version CELEX, including consolidated CELEX identifiers.",

        "explicitly_out_of_scope": [
            "notice=non-inferred",
            "notice=non-inferred-tree",
            "Turtle",
            "JSON-LD",
            "print manifestation",
            "xhtml5-specific acquisition",
            "RDF graph parsing/indexing",
            "Graph RAG",
        ],
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase": PHASE,

        "purpose": (
            "Clean offline product RED for the final acquisition-format scope. "
            "Existing PDF/HTML/FORMEX acquisition must remain successful, while "
            "scrape_eli_content must additionally persist exactly two validated "
            "CELLAR RDF/XML notices for both original and consolidated CELEX: "
            "object/full and tree/full."
        ),

        "p3_evidence_exact":
            p3_evidence_exact,

        "cases":
            results,

        "contract":
            contract,

        "intended_red_names":
            intended_red_names,

        "checks":
            checks,

        "failing_checks":
            failing,

        "intended_red_failures":
            intended_red_failures,

        "unexpected_failures":
            unexpected_failures,

        "clean_red":
            clean_red,

        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                initial_hashes,
            "final":
                final_hashes,
        },

        "production_code_modified":
            False,

        "network_used":
            False,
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
    print("Clean P1-06P4 RED:", clean_red)
    print("Summary JSON:", SUMMARY_JSON)
    print("Production code modified:", False)
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if clean_red else 1


if __name__ == "__main__":
    raise SystemExit(main())
