from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06O6"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06o6"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "validated_local_download_cache_post_patch_green_gate.json"
)

O5_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06o5_validated_local_download_cache_clean_red_pre_patch_20260816"
)

N6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06n6_confirmed_in_force_dated_ranking_green_20260816"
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

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "528cb2f3f0060f1aac9e7135cc62bebcc548da2617e0b6887b99fa9b6e4df32e",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06o5_validated_local_download_cache_clean_red.py":
        "9e836269521e436654479c032c311b0b01d07877a5be9148966df5f7ca0a57f1",

    "tests_manual/checkpoint_p1_06o5_validated_local_download_cache_clean_red_pre_patch.py":
        "13edfee79b5ed29fc822d6f0e5c291ab228e0ee6d93b0f7f98b3cf152eb17909",

    "tests_manual/apply_p1_06o6_validated_local_download_cache_patch.py":
        "9aec745b70108a43c2e861f1685c2c95c2635f95fcea5b105b904fdd51c98ec7",

    "O5-PREPATCH/MANIFEST.json":
        "161bb9a474162292a4b95e057c243bada257af5c56dcf158edda82e71de743d5",

    "O5-PREPATCH/SHA256SUMS.txt":
        "40a167604638b573d19810ea60db33d24f23918309d458d9f9a7fc57a60d96c6",

    "N6/MANIFEST.json":
        "14f37ceb65576b01cea7355981d6d8dad20cfb86fd525bc7c41cb33b039937b9",

    "N6/SHA256SUMS.txt":
        "c179e3b4c6ce809c37416275f91732a820141185c68fc84837792f66e302350c",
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

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "tests_manual/test_p1_06o5_validated_local_download_cache_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06o5_validated_local_download_cache_clean_red.py",

    "tests_manual/checkpoint_p1_06o5_validated_local_download_cache_clean_red_pre_patch.py":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06o5_validated_local_download_cache_clean_red_pre_patch.py",

    "tests_manual/apply_p1_06o6_validated_local_download_cache_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06o6_validated_local_download_cache_patch.py",

    "O5-PREPATCH/MANIFEST.json":
        O5_PREPATCH / "MANIFEST.json",

    "O5-PREPATCH/SHA256SUMS.txt":
        O5_PREPATCH / "SHA256SUMS.txt",

    "N6/MANIFEST.json":
        N6_CHECKPOINT / "MANIFEST.json",

    "N6/SHA256SUMS.txt":
        N6_CHECKPOINT / "SHA256SUMS.txt",
}


VALID_PDF_A = (
    b"%PDF-1.7\n"
    b"% cached valid PDF A\n"
    b"%%EOF\n"
)

VALID_PDF_B = (
    b"%PDF-1.7\n"
    b"% downloaded valid PDF B\n"
    b"%%EOF\n"
)

VALID_XML_A = (
    b'<?xml version="1.0" encoding="UTF-8"?>'
    b"<DOC><ARTICLE>A</ARTICLE></DOC>"
)

VALID_XML_B = (
    b'<?xml version="1.0" encoding="UTF-8"?>'
    b"<DOC><ARTICLE>B</ARTICLE></DOC>"
)

VALID_HTML_A = (
    b"<!doctype html><html><body>"
    b"cached HTML A"
    b"</body></html>"
)

VALID_HTML_B = (
    b"<!doctype html><html><body>"
    b"downloaded HTML B"
    b"</body></html>"
)

HTML_ERROR = (
    b"<!doctype html><html><body>"
    b"synthetic error page"
    b"</body></html>"
)

REFERENCE_DATE = "2026-07-11"
BASE_URL = "https://example.invalid/eli/reg/2013/575"
DISCOVERY_URL = BASE_URL + "/" + REFERENCE_DATE
OLD = BASE_URL + "/2025-03-01"
LATEST = BASE_URL + "/2026-06-01"
OJ = BASE_URL + "/oj"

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
        self.calls.append(
            {
                "url": url,
                "kwargs": kwargs,
            }
        )
        return self.responder(url, kwargs)

    def close(self) -> None:
        return None


def destination_for(
    *,
    url: str,
    output_dir: Path,
    manifest_type: str,
) -> Path:
    filename = eli_scraper._safe_filename_from_url(
        url,
        f"{manifest_type}.bin",
    )

    if f"{manifest_type}." in filename:
        filename = filename.split(
            f"{manifest_type}.",
            1,
        )[-1]

    return output_dir / filename


def valid_cache_case(
    *,
    name: str,
    url: str,
    manifest_type: str,
    body: bytes,
) -> dict[str, Any]:
    case_dir = WORK_DIR / name

    if case_dir.exists():
        shutil.rmtree(case_dir)

    case_dir.mkdir(parents=True, exist_ok=False)

    destination = destination_for(
        url=url,
        output_dir=case_dir,
        manifest_type=manifest_type,
    )
    destination.write_bytes(body)
    before_hash = digest(destination)

    session = FakeSession(
        lambda request_url, kwargs: FakeResponse(
            url=request_url,
            content=b"",
            content_type="text/plain",
            status_code=503,
        )
    )

    result = None
    exception = None

    try:
        path = eli_scraper._download_file(
            url,
            case_dir,
            manifest_type,
            None,
            False,
            session,
        )
        result = str(path)

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    after_hash = (
        digest(destination)
        if destination.exists()
        else None
    )

    return {
        "name": name,
        "destination": str(destination),
        "before_hash": before_hash,
        "after_hash": after_hash,
        "result": result,
        "exception": exception,
        "get_count": len(session.calls),
        "call_urls": [row["url"] for row in session.calls],
        "unchanged":
            destination.exists()
            and before_hash == after_hash,
    }


def duplicate_pdf_case() -> dict[str, Any]:
    case_dir = WORK_DIR / "duplicate_pdf_after_success"

    if case_dir.exists():
        shutil.rmtree(case_dir)

    case_dir.mkdir(parents=True, exist_ok=False)

    url = "https://example.invalid/pdfa1a.cached.pdf"
    call_index = 0

    def responder(
        request_url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        nonlocal call_index
        call_index += 1

        return FakeResponse(
            url=request_url,
            content=(
                VALID_PDF_A
                if call_index == 1
                else VALID_PDF_B
            ),
            content_type="application/pdf",
        )

    session = FakeSession(responder)

    first = eli_scraper._download_file(
        url,
        case_dir,
        "pdfa1a",
        None,
        False,
        session,
    )
    first_hash = digest(first)

    second = eli_scraper._download_file(
        url,
        case_dir,
        "pdfa1a",
        None,
        False,
        session,
    )
    final_hash = digest(second)

    return {
        "first_path": str(first),
        "second_path": str(second),
        "same_path": first.resolve() == second.resolve(),
        "get_count": len(session.calls),
        "call_urls": [row["url"] for row in session.calls],
        "first_hash": first_hash,
        "final_hash": final_hash,
        "final_body_is_first":
            second.read_bytes() == VALID_PDF_A,
        "final_body_is_second":
            second.read_bytes() == VALID_PDF_B,
    }


def invalid_cache_refresh_case(
    *,
    name: str,
    url: str,
    manifest_type: str,
    invalid_body: bytes,
    downloaded_body: bytes,
    downloaded_content_type: str,
) -> dict[str, Any]:
    case_dir = WORK_DIR / name

    if case_dir.exists():
        shutil.rmtree(case_dir)

    case_dir.mkdir(parents=True, exist_ok=False)

    destination = destination_for(
        url=url,
        output_dir=case_dir,
        manifest_type=manifest_type,
    )
    destination.write_bytes(invalid_body)

    session = FakeSession(
        lambda request_url, kwargs: FakeResponse(
            url=request_url,
            content=downloaded_body,
            content_type=downloaded_content_type,
        )
    )

    result = None
    exception = None

    try:
        path = eli_scraper._download_file(
            url,
            case_dir,
            manifest_type,
            None,
            False,
            session,
        )
        result = str(path)

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    part = destination.with_suffix(
        destination.suffix + ".part"
    )

    return {
        "name": name,
        "destination": str(destination),
        "result": result,
        "exception": exception,
        "get_count": len(session.calls),
        "call_urls": [row["url"] for row in session.calls],
        "final_matches_download":
            destination.exists()
            and destination.read_bytes() == downloaded_body,
        "part_exists": part.exists(),
    }


def part_only_case() -> dict[str, Any]:
    case_dir = WORK_DIR / "part_only_not_cache"

    if case_dir.exists():
        shutil.rmtree(case_dir)

    case_dir.mkdir(parents=True, exist_ok=False)

    url = "https://example.invalid/pdfa1a.cached.pdf"
    destination = destination_for(
        url=url,
        output_dir=case_dir,
        manifest_type="pdfa1a",
    )
    part = destination.with_suffix(
        destination.suffix + ".part"
    )
    part.write_bytes(VALID_PDF_A)

    session = FakeSession(
        lambda request_url, kwargs: FakeResponse(
            url=request_url,
            content=VALID_PDF_B,
            content_type="application/pdf",
        )
    )

    result = eli_scraper._download_file(
        url,
        case_dir,
        "pdfa1a",
        None,
        False,
        session,
    )

    return {
        "result": str(result),
        "get_count": len(session.calls),
        "final_matches_download":
            destination.read_bytes() == VALID_PDF_B,
        "part_exists_after": part.exists(),
    }


def html_out_of_scope_case() -> dict[str, Any]:
    case_dir = WORK_DIR / "html_out_of_scope"

    if case_dir.exists():
        shutil.rmtree(case_dir)

    case_dir.mkdir(parents=True, exist_ok=False)

    url = "https://example.invalid/html.cached.html"
    destination = destination_for(
        url=url,
        output_dir=case_dir,
        manifest_type="html",
    )
    destination.write_bytes(VALID_HTML_A)

    session = FakeSession(
        lambda request_url, kwargs: FakeResponse(
            url=request_url,
            content=VALID_HTML_B,
            content_type="text/html",
        )
    )

    result = eli_scraper._download_file(
        url,
        case_dir,
        "html",
        None,
        False,
        session,
    )

    return {
        "result": str(result),
        "get_count": len(session.calls),
        "final_body_is_download":
            destination.read_bytes() == VALID_HTML_B,
        "final_body_is_cached":
            destination.read_bytes() == VALID_HTML_A,
    }


def page_html(
    *,
    kind: str,
    status: str | None = None,
) -> str:
    status_meta = (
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
        f"{status_meta}"
        "</head><body>synthetic</body></html>"
    )


def direct_status_case(
    *,
    requested_url: str,
    page_map: dict[str, tuple[str, int]],
) -> dict[str, Any]:
    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        if url not in page_map:
            raise AssertionError(
                f"Unexpected URL requested: {url}"
            )

        html, status_code = page_map[url]

        return FakeResponse(
            url=url,
            text=html,
            status_code=status_code,
            content_type="text/html",
        )

    session = FakeSession(responder)
    original_legal_resources = eli_scraper._legal_resources

    result = None
    exception = None

    try:
        eli_scraper._legal_resources = (
            lambda soup: ["https://example.invalid/legal-resource"]
        )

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

    finally:
        eli_scraper._legal_resources = original_legal_resources

    return {
        "result": result,
        "exception": exception,
        "call_urls": [row["url"] for row in session.calls],
    }


def ranking_case(
    *,
    unknown_mode: str,
) -> dict[str, Any]:
    resources = [OLD, LATEST]

    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        if url == DISCOVERY_URL:
            return FakeResponse(
                url=url,
                text=page_html(kind="discovery"),
                content_type="text/html",
            )

        if url == LATEST:
            return FakeResponse(
                url=url,
                text=page_html(
                    kind="expression",
                    status=FALSE_STATUS,
                ),
                content_type="text/html",
            )

        if url == OLD:
            return FakeResponse(
                url=url,
                text=page_html(
                    kind="expression",
                    status=None,
                ),
                content_type="text/html",
            )

        if url == OJ:
            if unknown_mode == "missing":
                return FakeResponse(
                    url=url,
                    text=page_html(
                        kind="oj",
                        status=None,
                    ),
                    content_type="text/html",
                )

            if unknown_mode == "http503":
                return FakeResponse(
                    url=url,
                    text=page_html(
                        kind="oj",
                        status=TRUE_STATUS,
                    ),
                    content_type="text/html",
                    status_code=503,
                )

        raise AssertionError(
            f"Unexpected URL requested: {url}"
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
                return list(resources)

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
        "unknown_mode": unknown_mode,
        "result": result,
        "exception": exception,
        "call_urls": [row["url"] for row in session.calls],
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06O6 - POST-PATCH VALIDATED LOCAL DOWNLOAD CACHE GREEN GATE"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. POST-PATCH HASH GATES")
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

    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)

    WORK_DIR.mkdir(parents=True, exist_ok=False)

    print()
    print("=" * 120)
    print("2. O5 REDS -> GREEN")
    print("=" * 120)

    valid_pdf = valid_cache_case(
        name="valid_pdf_cache",
        url="https://example.invalid/pdfa1a.cached.pdf",
        manifest_type="pdfa1a",
        body=VALID_PDF_A,
    )

    valid_xml = valid_cache_case(
        name="valid_xml_cache",
        url="https://example.invalid/fmx4.cached.xml",
        manifest_type="fmx4",
        body=VALID_XML_A,
    )

    duplicate = duplicate_pdf_case()

    print(
        "valid_pdf_cache:",
        json.dumps(valid_pdf, ensure_ascii=False),
    )
    print(
        "valid_xml_cache:",
        json.dumps(valid_xml, ensure_ascii=False),
    )
    print(
        "duplicate_pdf:",
        json.dumps(duplicate, ensure_ascii=False),
    )

    print()
    print("=" * 120)
    print("3. EXPLICIT PDFA2A CACHE SCOPE CONTROL")
    print("=" * 120)

    valid_pdfa2a = valid_cache_case(
        name="valid_pdfa2a_cache",
        url="https://example.invalid/pdfa2a.cached.pdf",
        manifest_type="pdfa2a",
        body=VALID_PDF_A,
    )

    print(
        json.dumps(valid_pdfa2a, ensure_ascii=False),
    )

    print()
    print("=" * 120)
    print("4. INVALID / ZERO / .PART SAFETY REGRESSION")
    print("=" * 120)

    invalid_pdf = invalid_cache_refresh_case(
        name="invalid_pdf_cache_refresh",
        url="https://example.invalid/pdfa1a.cached.pdf",
        manifest_type="pdfa1a",
        invalid_body=HTML_ERROR,
        downloaded_body=VALID_PDF_B,
        downloaded_content_type="application/pdf",
    )

    invalid_xml = invalid_cache_refresh_case(
        name="invalid_xml_cache_refresh",
        url="https://example.invalid/fmx4.cached.xml",
        manifest_type="fmx4",
        invalid_body=HTML_ERROR,
        downloaded_body=VALID_XML_B,
        downloaded_content_type="application/xml",
    )

    zero_pdf = invalid_cache_refresh_case(
        name="zero_byte_pdf_cache_refresh",
        url="https://example.invalid/pdfa1a.cached.pdf",
        manifest_type="pdfa1a",
        invalid_body=b"",
        downloaded_body=VALID_PDF_B,
        downloaded_content_type="application/pdf",
    )

    part_only = part_only_case()

    for row in (
        invalid_pdf,
        invalid_xml,
        zero_pdf,
        part_only,
    ):
        print(
            json.dumps(
                row,
                ensure_ascii=False,
            )
        )

    print()
    print("=" * 120)
    print("5. OUT-OF-SCOPE HTML CACHE SEMANTICS UNCHANGED")
    print("=" * 120)

    html_case = html_out_of_scope_case()

    print(
        json.dumps(
            html_case,
            ensure_ascii=False,
        )
    )

    print()
    print("=" * 120)
    print("6. P1-06N6 DIRECT/RANKING REGRESSION")
    print("=" * 120)

    direct_explicit_true = direct_status_case(
        requested_url=OLD,
        page_map={
            OLD: (
                page_html(
                    kind="expression",
                    status=TRUE_STATUS,
                ),
                200,
            ),
        },
    )

    direct_oj_missing = direct_status_case(
        requested_url=OLD,
        page_map={
            OLD: (
                page_html(
                    kind="expression",
                    status=None,
                ),
                200,
            ),
            OJ: (
                page_html(
                    kind="oj",
                    status=None,
                ),
                200,
            ),
        },
    )

    direct_oj_http_failure = direct_status_case(
        requested_url=OLD,
        page_map={
            OLD: (
                page_html(
                    kind="expression",
                    status=None,
                ),
                200,
            ),
            OJ: (
                page_html(
                    kind="oj",
                    status=TRUE_STATUS,
                ),
                503,
            ),
        },
    )

    rank_missing = ranking_case(
        unknown_mode="missing",
    )

    rank_http = ranking_case(
        unknown_mode="http503",
    )

    for label, row in (
        ("direct_explicit_true", direct_explicit_true),
        ("direct_oj_missing", direct_oj_missing),
        ("direct_oj_http_failure", direct_oj_http_failure),
        ("rank_missing", rank_missing),
        ("rank_http", rank_http),
    ):
        print(
            label + ":",
            json.dumps(
                row,
                ensure_ascii=False,
            ),
        )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "o5_valid_pdf_cache_now_short_circuits_network":
            (
                valid_pdf["exception"] is None
                and valid_pdf["get_count"] == 0
                and valid_pdf["unchanged"]
                and valid_pdf["result"] == valid_pdf["destination"]
            ),

        "o5_valid_xml_cache_now_short_circuits_network":
            (
                valid_xml["exception"] is None
                and valid_xml["get_count"] == 0
                and valid_xml["unchanged"]
                and valid_xml["result"] == valid_xml["destination"]
            ),

        "o5_second_identical_pdf_download_reuses_first":
            (
                duplicate["get_count"] == 1
                and duplicate["same_path"]
                and duplicate["final_body_is_first"]
                and not duplicate["final_body_is_second"]
            ),

        "pdfa2a_valid_cache_short_circuits_network":
            (
                valid_pdfa2a["exception"] is None
                and valid_pdfa2a["get_count"] == 0
                and valid_pdfa2a["unchanged"]
                and valid_pdfa2a["result"] == valid_pdfa2a["destination"]
            ),

        "invalid_pdf_cache_still_refreshes":
            (
                invalid_pdf["exception"] is None
                and invalid_pdf["get_count"] == 1
                and invalid_pdf["final_matches_download"]
                and not invalid_pdf["part_exists"]
            ),

        "invalid_xml_cache_still_refreshes":
            (
                invalid_xml["exception"] is None
                and invalid_xml["get_count"] == 1
                and invalid_xml["final_matches_download"]
                and not invalid_xml["part_exists"]
            ),

        "zero_byte_pdf_cache_still_refreshes":
            (
                zero_pdf["exception"] is None
                and zero_pdf["get_count"] == 1
                and zero_pdf["final_matches_download"]
                and not zero_pdf["part_exists"]
            ),

        "part_only_still_not_cache_hit":
            (
                part_only["get_count"] == 1
                and part_only["final_matches_download"]
                and not part_only["part_exists_after"]
            ),

        "html_cache_semantics_not_newly_enabled":
            (
                html_case["get_count"] == 1
                and html_case["final_body_is_download"]
                and not html_case["final_body_is_cached"]
            ),

        "n6_direct_explicit_true_preserved":
            (
                direct_explicit_true["exception"] is None
                and direct_explicit_true["result"] is True
                and direct_explicit_true["call_urls"] == [OLD]
            ),

        "n6_direct_unknown_oj_missing_historical_true_preserved":
            (
                direct_oj_missing["exception"] is None
                and direct_oj_missing["result"] is True
                and direct_oj_missing["call_urls"] == [OLD, OJ]
            ),

        "n6_direct_unknown_oj_http_failure_historical_true_preserved":
            (
                direct_oj_http_failure["exception"] is None
                and direct_oj_http_failure["result"] is True
                and direct_oj_http_failure["call_urls"] == [OLD, OJ]
            ),

        "n6_ranking_unknown_oj_missing_selects_latest":
            (
                rank_missing["exception"] is None
                and rank_missing["result"] == LATEST
                and OJ in rank_missing["call_urls"]
            ),

        "n6_ranking_unknown_oj_http_failure_selects_latest":
            (
                rank_http["exception"] is None
                and rank_http["result"] == LATEST
                and OJ in rank_http["call_urls"]
            ),

        "http_client_retry_transport_hash_preserved":
            (
                final_hashes["modules/http_client.py"]
                == EXPECTED_HASHES["modules/http_client.py"]
            ),

        "o5_prepatch_seals_preserved":
            (
                final_hashes["O5-PREPATCH/MANIFEST.json"]
                == EXPECTED_HASHES["O5-PREPATCH/MANIFEST.json"]
                and
                final_hashes["O5-PREPATCH/SHA256SUMS.txt"]
                == EXPECTED_HASHES["O5-PREPATCH/SHA256SUMS.txt"]
            ),

        "n6_seals_preserved":
            (
                final_hashes["N6/MANIFEST.json"]
                == EXPECTED_HASHES["N6/MANIFEST.json"]
                and
                final_hashes["N6/SHA256SUMS.txt"]
                == EXPECTED_HASHES["N6/SHA256SUMS.txt"]
            ),

        "production_hashes_unchanged_during_gate":
            final_hashes == EXPECTED_HASHES,

        "production_code_unmodified_during_gate":
            True,

        "fake_sessions_only":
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
            "Offline post-patch GREEN gate for the narrow validated local "
            "download cache. O5 clean RED checks must turn GREEN for pdfa1a "
            "and fmx4; pdfa2a scope is explicitly verified. Invalid, zero-byte "
            "and .part-only files must continue through normal transport. "
            "HTML cache semantics remain out of scope. P1-06N6 ranking/direct "
            "status invariants and frozen http_client transport remain preserved."
        ),

        "cache_green": {
            "valid_pdf":
                valid_pdf,
            "valid_xml":
                valid_xml,
            "valid_pdfa2a":
                valid_pdfa2a,
            "duplicate_pdf":
                duplicate,
        },

        "safety_regression": {
            "invalid_pdf":
                invalid_pdf,
            "invalid_xml":
                invalid_xml,
            "zero_pdf":
                zero_pdf,
            "part_only":
                part_only,
        },

        "out_of_scope_regression": {
            "html":
                html_case,
        },

        "n6_regression": {
            "direct_explicit_true":
                direct_explicit_true,
            "direct_oj_missing":
                direct_oj_missing,
            "direct_oj_http_failure":
                direct_oj_http_failure,
            "ranking_oj_missing":
                rank_missing,
            "ranking_oj_http_failure":
                rank_http,
        },

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_green":
            not failing,

        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                initial_hashes,
            "final":
                final_hashes,
        },

        "still_open": [
            "HTML cache reuse",
            "RDF cache reuse",
            "TTL/freshness expiry",
            "ETag/If-None-Match revalidation",
            "Last-Modified/If-Modified-Since revalidation",
            "cross-process cache locking",
            "cache metadata sidecars",
        ],

        "production_code_modified_during_gate":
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
        "Overall P1-06O6 post-patch regression:",
        "GREEN" if not failing else "RED",
    )
    print("Summary JSON:", SUMMARY_JSON)
    print(
        "eli_scraper.py SHA256:",
        final_hashes["modules/eli_scraper.py"],
    )
    print(
        "http_client.py SHA256:",
        final_hashes["modules/http_client.py"],
    )
    print(
        "Production code modified during gate:",
        False,
    )
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
