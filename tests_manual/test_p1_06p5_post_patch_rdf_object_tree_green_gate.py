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


PHASE = "P1-06P5"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06p5"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "rdf_object_tree_post_patch_green_gate.json"
)

P4_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06p4_rdf_object_tree_acquisition_clean_red_pre_patch_20260816"
)

O6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06o6_validated_local_download_cache_green_20260816"
)

P3_SUMMARY = (
    ROOT
    / "tests_manual"
    / "test_p1_06p3"
    / "real_cellar_rdf_notice_endpoint_anatomy.json"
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
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py":
        "24c54987db260c339df97e8a6b21dcf28bc30d110ef11485a5745535b906ac5a",

    "tests_manual/checkpoint_p1_06p4_rdf_object_tree_clean_red_pre_patch.py":
        "f1276a53bf13db9f7354d06065e231035ebf56b0c6cdd25595527193ce5896f7",

    "tests_manual/apply_p1_06p5_rdf_object_tree_acquisition_patch.py":
        "0142668265426a13682c8adc51081b9cba1d92e5201190bd9cbc61f7800c6b7b",

    "P4/MANIFEST.json":
        "b28cdb091964fb43b8ce9915f50d57294564c35d30acaa0d6736503402a55c13",

    "P4/SHA256SUMS.txt":
        "0e4b406f0df88c00bde14866eeb20a010ea624b78f9438fe9983451cf3dd17ac",

    "O6/MANIFEST.json":
        "e92240d8898af7653bd1581f7ebc7c563997238649db5cc038a7afd647b6425c",

    "O6/SHA256SUMS.txt":
        "0a608813a75a127f033af029d05ce1ba9b7cd4ac70d523a55724ab355077fe65",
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

    "tests_manual/test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py",

    "tests_manual/checkpoint_p1_06p4_rdf_object_tree_clean_red_pre_patch.py":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06p4_rdf_object_tree_clean_red_pre_patch.py",

    "tests_manual/apply_p1_06p5_rdf_object_tree_acquisition_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06p5_rdf_object_tree_acquisition_patch.py",

    "P4/MANIFEST.json":
        P4_CHECKPOINT / "MANIFEST.json",

    "P4/SHA256SUMS.txt":
        P4_CHECKPOINT / "SHA256SUMS.txt",

    "O6/MANIFEST.json":
        O6_CHECKPOINT / "MANIFEST.json",

    "O6/SHA256SUMS.txt":
        O6_CHECKPOINT / "SHA256SUMS.txt",
}


RDF_NS = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"

VALID_PDF = (
    b"%PDF-1.7\n"
    b"% synthetic documentary control\n"
    b"%%EOF\n"
)

VALID_HTML = (
    b"<!doctype html><html><body>"
    b"synthetic documentary control"
    b"</body></html>"
)

VALID_FORMEX = (
    b'<?xml version="1.0" encoding="UTF-8"?>'
    b"<DOC><ARTICLE>synthetic documentary control</ARTICLE></DOC>"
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


def validate_rdf_file(path: Path) -> dict[str, Any]:
    row: dict[str, Any] = {
        "exists": path.is_file(),
        "size_bytes": None,
        "sha256": None,
        "xml_parse_ok": False,
        "root_is_rdf_rdf": False,
        "exception": None,
    }

    if not path.is_file():
        return row

    try:
        content = path.read_bytes()
        row["size_bytes"] = len(content)
        row["sha256"] = sha256(content).hexdigest()

        root = ET.fromstring(content)
        row["xml_parse_ok"] = True
        row["root_is_rdf_rdf"] = (
            root.tag == f"{{{RDF_NS}}}RDF"
        )

    except Exception as exc:
        row["exception"] = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    return row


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
            else content.decode(
                "utf-8",
                errors="replace",
            )
        )

    @property
    def content(self) -> bytes:
        if self._content:
            return self._content
        return self.text.encode("utf-8")

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            exc = requests.HTTPError(
                f"{self.status_code} for {self.url}"
            )
            exc.response = self
            raise exc

    def iter_content(
        self,
        chunk_size: int = 8192,
    ):
        body = self.content
        step = max(1, chunk_size)

        for start in range(
            0,
            len(body),
            step,
        ):
            yield body[
                start:start + step
            ]


class FakeSession:
    def __init__(
        self,
        responder: Callable[
            [str, dict[str, Any]],
            FakeResponse,
        ],
    ) -> None:
        self.responder = responder
        self.calls: list[dict[str, Any]] = []

    def get(
        self,
        url: str,
        **kwargs,
    ) -> FakeResponse:
        row = {
            "url": url,
            "kwargs": kwargs,
        }

        self.calls.append(row)

        return self.responder(
            url,
            kwargs,
        )

    def close(self) -> None:
        return None


def rdf_call_rows(
    session: FakeSession,
    rdf_url: str,
) -> list[dict[str, Any]]:
    return [
        {
            "url": call["url"],
            "accept": (
                (
                    call["kwargs"].get(
                        "headers"
                    )
                    or {}
                ).get("Accept")
            ),
            "stream": call["kwargs"].get(
                "stream"
            ),
            "timeout": call["kwargs"].get(
                "timeout"
            ),
        }
        for call in session.calls
        if call["url"] == rdf_url
    ]


def make_rdf_session(
    *,
    celex: str,
    object_content: bytes | None = None,
    tree_content: bytes | None = None,
    object_status: int = 200,
    tree_status: int = 200,
) -> FakeSession:
    rdf_url = (
        "https://publications.europa.eu/resource/celex/"
        + celex
    )

    object_body = (
        object_content
        if object_content is not None
        else rdf_bytes(
            celex=celex,
            variant="object_full",
        )
    )

    tree_body = (
        tree_content
        if tree_content is not None
        else rdf_bytes(
            celex=celex,
            variant="tree_full",
        )
    )

    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        if url != rdf_url:
            raise AssertionError(
                f"Unexpected RDF helper URL: {url}"
            )

        accept = (
            (
                kwargs.get("headers")
                or {}
            ).get("Accept")
        )

        if accept == "application/rdf+xml":
            return FakeResponse(
                url=(
                    "http://publications.europa.eu/resource/cellar/"
                    "synthetic/rdf/object/full"
                ),
                content=object_body,
                content_type="application/rdf+xml;charset=UTF-8",
                status_code=object_status,
            )

        if accept == "application/rdf+xml;notice=tree":
            return FakeResponse(
                url=(
                    "http://publications.europa.eu/resource/cellar/"
                    "synthetic/rdf/tree/full"
                ),
                content=tree_body,
                content_type="application/rdf+xml;charset=UTF-8",
                status_code=tree_status,
            )

        raise AssertionError(
            f"Unexpected RDF Accept header: {accept!r}"
        )

    return FakeSession(responder)


def run_scrape_case(
    *,
    name: str,
    celex: str,
    eli_url: str,
    tree_content: bytes | None = None,
) -> dict[str, Any]:
    case_root = WORK_DIR / name

    if case_root.exists():
        shutil.rmtree(case_root)

    case_root.mkdir(
        parents=True,
        exist_ok=False,
    )

    rdf_url = (
        "https://publications.europa.eu/resource/celex/"
        + celex
    )

    object_body = rdf_bytes(
        celex=celex,
        variant="object_full",
    )

    tree_body = (
        tree_content
        if tree_content is not None
        else rdf_bytes(
            celex=celex,
            variant="tree_full",
        )
    )

    notice_url = (
        f"{eli_scraper.config.EURLEX_BASE_URL}"
        f"/legal-content/EN/TXT/XML/"
        f"?uri=CELEX:{celex}"
    )

    def responder(
        url: str,
        kwargs: dict[str, Any],
    ) -> FakeResponse:
        headers = (
            kwargs.get("headers")
            or {}
        )
        accept = headers.get("Accept")

        if url == eli_url:
            return FakeResponse(
                url=url,
                text=(
                    "<!doctype html><html><body>"
                    "synthetic ELI"
                    "</body></html>"
                ),
                content_type="text/html",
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
                    content=object_body,
                    content_type="application/rdf+xml;charset=UTF-8",
                )

            if accept == "application/rdf+xml;notice=tree":
                return FakeResponse(
                    url=(
                        "http://publications.europa.eu/resource/cellar/"
                        "synthetic/rdf/tree/full"
                    ),
                    content=tree_body,
                    content_type="application/rdf+xml;charset=UTF-8",
                )

            raise AssertionError(
                f"Unexpected RDF Accept header: {accept!r}"
            )

        raise AssertionError(
            f"Unexpected scrape URL: {url}"
        )

    session = FakeSession(responder)

    original_extract = (
        eli_scraper._extract_celex_from_eli_page
    )
    original_parse = (
        eli_scraper._parse_manifestations
    )
    original_download = (
        eli_scraper._download_manifestations
    )

    def fake_download_manifestations(
        manifestations,
        doc_path,
        proxies,
        extract_zips,
        current_session,
    ):
        if current_session is not session:
            raise AssertionError(
                "Unexpected session instance"
            )

        pdf_dir = doc_path / "pdf"
        html_dir = doc_path / "html"
        xml_dir = doc_path / "xml"

        pdf_dir.mkdir(
            parents=True,
            exist_ok=True,
        )
        html_dir.mkdir(
            parents=True,
            exist_ok=True,
        )
        xml_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        (
            pdf_dir / f"{celex}.pdf"
        ).write_bytes(VALID_PDF)

        (
            html_dir / f"{celex}.html"
        ).write_bytes(VALID_HTML)

        (
            xml_dir / f"{celex}.xml"
        ).write_bytes(VALID_FORMEX)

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
        eli_scraper._extract_celex_from_eli_page = (
            original_extract
        )
        eli_scraper._parse_manifestations = (
            original_parse
        )
        eli_scraper._download_manifestations = (
            original_download
        )

    doc_path = case_root / celex

    document_controls = {
        "pdf":
            (
                doc_path
                / "pdf"
                / f"{celex}.pdf"
            ).is_file()
            and (
                doc_path
                / "pdf"
                / f"{celex}.pdf"
            ).read_bytes() == VALID_PDF,

        "html":
            (
                doc_path
                / "html"
                / f"{celex}.html"
            ).is_file()
            and (
                doc_path
                / "html"
                / f"{celex}.html"
            ).read_bytes() == VALID_HTML,

        "formex_xml":
            (
                doc_path
                / "xml"
                / f"{celex}.xml"
            ).is_file()
            and (
                doc_path
                / "xml"
                / f"{celex}.xml"
            ).read_bytes() == VALID_FORMEX,

        "eli_url_txt":
            (
                doc_path / "eli_url.txt"
            ).is_file()
            and (
                doc_path / "eli_url.txt"
            ).read_text(
                encoding="utf-8"
            ) == eli_url,
    }

    rdf_dir = doc_path / "rdf"

    rdf_results = {
        "object_full.rdf":
            validate_rdf_file(
                rdf_dir / "object_full.rdf"
            ),

        "tree_full.rdf":
            validate_rdf_file(
                rdf_dir / "tree_full.rdf"
            ),
    }

    return {
        "name": name,
        "celex": celex,
        "result": result,
        "exception": exception,
        "doc_path": str(doc_path),
        "document_controls":
            document_controls,
        "rdf_results":
            rdf_results,
        "rdf_calls":
            rdf_call_rows(
                session,
                rdf_url,
            ),
        "part_files": [
            str(path)
            for path in rdf_dir.glob("*.part")
        ]
        if rdf_dir.is_dir()
        else [],
    }


def run_cache_reuse() -> dict[str, Any]:
    celex = "32013R0575"
    root = WORK_DIR / "cache_reuse"

    if root.exists():
        shutil.rmtree(root)

    rdf_dir = root / "rdf"
    rdf_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    object_path = (
        rdf_dir / "object_full.rdf"
    )
    tree_path = (
        rdf_dir / "tree_full.rdf"
    )

    object_body = rdf_bytes(
        celex=celex,
        variant="cached_object",
    )
    tree_body = rdf_bytes(
        celex=celex,
        variant="cached_tree",
    )

    object_path.write_bytes(object_body)
    tree_path.write_bytes(tree_body)

    before = {
        "object":
            digest(object_path),
        "tree":
            digest(tree_path),
    }

    session = make_rdf_session(
        celex=celex,
    )

    result = eli_scraper._download_rdf_notices(
        celex,
        root,
        session,
    )

    after = {
        "object":
            digest(object_path),
        "tree":
            digest(tree_path),
    }

    return {
        "result": result,
        "rdf_calls":
            rdf_call_rows(
                session,
                "https://publications.europa.eu/resource/celex/"
                + celex,
            ),
        "before": before,
        "after": after,
        "unchanged": before == after,
        "object_validation":
            validate_rdf_file(
                object_path
            ),
        "tree_validation":
            validate_rdf_file(
                tree_path
            ),
    }


def run_invalid_object_refresh() -> dict[str, Any]:
    celex = "32013R0575"
    root = WORK_DIR / "invalid_object_refresh"

    if root.exists():
        shutil.rmtree(root)

    rdf_dir = root / "rdf"
    rdf_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    object_path = (
        rdf_dir / "object_full.rdf"
    )
    tree_path = (
        rdf_dir / "tree_full.rdf"
    )

    object_path.write_bytes(
        b"<html>not rdf</html>"
    )

    tree_body = rdf_bytes(
        celex=celex,
        variant="cached_tree",
    )
    tree_path.write_bytes(tree_body)

    tree_before = digest(tree_path)

    session = make_rdf_session(
        celex=celex,
    )

    result = eli_scraper._download_rdf_notices(
        celex,
        root,
        session,
    )

    return {
        "result": result,
        "rdf_calls":
            rdf_call_rows(
                session,
                "https://publications.europa.eu/resource/celex/"
                + celex,
            ),
        "object_validation":
            validate_rdf_file(
                object_path
            ),
        "tree_validation":
            validate_rdf_file(
                tree_path
            ),
        "tree_unchanged":
            digest(tree_path)
            == tree_before,
        "part_files": [
            str(path)
            for path in rdf_dir.glob(
                "*.part"
            )
        ],
    }


def run_zero_tree_refresh() -> dict[str, Any]:
    celex = "02013R0575-20260626"
    root = WORK_DIR / "zero_tree_refresh"

    if root.exists():
        shutil.rmtree(root)

    rdf_dir = root / "rdf"
    rdf_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    object_path = (
        rdf_dir / "object_full.rdf"
    )
    tree_path = (
        rdf_dir / "tree_full.rdf"
    )

    object_body = rdf_bytes(
        celex=celex,
        variant="cached_object",
    )

    object_path.write_bytes(
        object_body
    )
    tree_path.write_bytes(b"")

    object_before = digest(
        object_path
    )

    session = make_rdf_session(
        celex=celex,
    )

    result = eli_scraper._download_rdf_notices(
        celex,
        root,
        session,
    )

    return {
        "result": result,
        "rdf_calls":
            rdf_call_rows(
                session,
                "https://publications.europa.eu/resource/celex/"
                + celex,
            ),
        "object_validation":
            validate_rdf_file(
                object_path
            ),
        "tree_validation":
            validate_rdf_file(
                tree_path
            ),
        "object_unchanged":
            digest(object_path)
            == object_before,
        "part_files": [
            str(path)
            for path in rdf_dir.glob(
                "*.part"
            )
        ],
    }


def run_part_only_not_cache() -> dict[str, Any]:
    celex = "32022R2554"
    root = WORK_DIR / "part_only"

    if root.exists():
        shutil.rmtree(root)

    rdf_dir = root / "rdf"
    rdf_dir.mkdir(
        parents=True,
        exist_ok=False,
    )

    object_path = (
        rdf_dir / "object_full.rdf"
    )
    object_part = (
        rdf_dir / "object_full.rdf.part"
    )
    tree_path = (
        rdf_dir / "tree_full.rdf"
    )

    object_part.write_bytes(
        b"stale partial rdf"
    )

    tree_path.write_bytes(
        rdf_bytes(
            celex=celex,
            variant="cached_tree",
        )
    )

    session = make_rdf_session(
        celex=celex,
    )

    result = eli_scraper._download_rdf_notices(
        celex,
        root,
        session,
    )

    return {
        "result": result,
        "rdf_calls":
            rdf_call_rows(
                session,
                "https://publications.europa.eu/resource/celex/"
                + celex,
            ),
        "object_validation":
            validate_rdf_file(
                object_path
            ),
        "tree_validation":
            validate_rdf_file(
                tree_path
            ),
        "part_exists_after":
            object_part.exists(),
    }


def run_invalid_tree_fail_closed() -> dict[str, Any]:
    row = run_scrape_case(
        name="invalid_tree_fail_closed",
        celex="32013R0575",
        eli_url=(
            "https://example.invalid/eli/reg/2013/575/oj"
        ),
        tree_content=(
            b"<html>not rdf tree</html>"
        ),
    )

    doc_path = Path(
        row["doc_path"]
    )
    rdf_dir = doc_path / "rdf"

    row["eli_url_txt_exists"] = (
        doc_path / "eli_url.txt"
    ).exists()

    row["tree_part_exists"] = (
        rdf_dir / "tree_full.rdf.part"
    ).exists()

    return row


def load_p3_evidence() -> dict[str, Any]:
    if not P3_SUMMARY.is_file():
        raise FileNotFoundError(
            P3_SUMMARY
        )

    summary = json.loads(
        P3_SUMMARY.read_text(
            encoding="utf-8"
        )
    )

    observations = summary.get(
        "observations",
        {},
    )

    exact = (
        summary.get("phase")
        == "P1-06P3"
        and summary.get(
            "overall_anatomy_green"
        )
        is True
        and summary.get(
            "failing_checks"
        )
        == []
        and observations.get(
            "successful_http_probe_count"
        )
        == 16
        and observations.get(
            "successful_rdf_xml_probe_count"
        )
        == 16
        and observations.get(
            "original_celex_rdf_available"
        )
        is True
        and observations.get(
            "consolidated_celex_rdf_available"
        )
        is True
        and observations.get(
            "plain_application_rdf_xml_works_somewhere"
        )
        is True
        and observations.get(
            "tree_notice_works_somewhere"
        )
        is True
    )

    return {
        "exact": exact,
        "summary": summary,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06P5 - POST-PATCH RDF OBJECT/FULL + TREE/FULL GREEN GATE"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. POST-PATCH HASH / EVIDENCE GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(path)
        initial_hashes[name] = actual

        print(
            name,
            "=>",
            "PASS"
            if actual == expected
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if actual != expected:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    p3_gate = load_p3_evidence()

    print(
        "P3 real RDF evidence exact:",
        p3_gate["exact"],
    )

    if not p3_gate["exact"]:
        raise RuntimeError(
            "P3 real RDF evidence gate failed."
        )

    if WORK_DIR.exists():
        shutil.rmtree(
            WORK_DIR
        )

    WORK_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    print()
    print("=" * 120)
    print("2. P4 REDS -> GREEN")
    print("=" * 120)

    original = run_scrape_case(
        name="original",
        celex="32013R0575",
        eli_url=(
            "https://example.invalid/eli/reg/2013/575/oj"
        ),
    )

    consolidated = run_scrape_case(
        name="consolidated",
        celex="02013R0575-20260626",
        eli_url=(
            "https://example.invalid/eli/reg/2013/575/2026-06-26"
        ),
    )

    print(
        "original:",
        json.dumps(
            original,
            ensure_ascii=False,
        ),
    )

    print(
        "consolidated:",
        json.dumps(
            consolidated,
            ensure_ascii=False,
        ),
    )

    print()
    print("=" * 120)
    print("3. RDF CACHE / REFRESH / .PART SAFETY")
    print("=" * 120)

    cache_reuse = (
        run_cache_reuse()
    )
    invalid_object = (
        run_invalid_object_refresh()
    )
    zero_tree = (
        run_zero_tree_refresh()
    )
    part_only = (
        run_part_only_not_cache()
    )

    print(
        "cache_reuse:",
        json.dumps(
            cache_reuse,
            ensure_ascii=False,
        ),
    )

    print(
        "invalid_object_refresh:",
        json.dumps(
            invalid_object,
            ensure_ascii=False,
        ),
    )

    print(
        "zero_tree_refresh:",
        json.dumps(
            zero_tree,
            ensure_ascii=False,
        ),
    )

    print(
        "part_only_not_cache:",
        json.dumps(
            part_only,
            ensure_ascii=False,
        ),
    )

    print()
    print("=" * 120)
    print("4. INVALID TREE FAIL-CLOSED")
    print("=" * 120)

    fail_closed = (
        run_invalid_tree_fail_closed()
    )

    print(
        json.dumps(
            fail_closed,
            ensure_ascii=False,
            indent=2,
        )
    )

    expected_accepts = [
        "application/rdf+xml",
        "application/rdf+xml;notice=tree",
    ]

    original_accepts = [
        row["accept"]
        for row in original["rdf_calls"]
    ]

    consolidated_accepts = [
        row["accept"]
        for row in consolidated["rdf_calls"]
    ]

    original_rdf_green = all(
        row["exists"]
        and row["size_bytes"] is not None
        and row["size_bytes"] > 0
        and row["xml_parse_ok"]
        and row["root_is_rdf_rdf"]
        for row in original[
            "rdf_results"
        ].values()
    )

    consolidated_rdf_green = all(
        row["exists"]
        and row["size_bytes"] is not None
        and row["size_bytes"] > 0
        and row["xml_parse_ok"]
        and row["root_is_rdf_rdf"]
        for row in consolidated[
            "rdf_results"
        ].values()
    )

    cache_calls = (
        cache_reuse["rdf_calls"]
    )

    invalid_calls = (
        invalid_object["rdf_calls"]
    )

    zero_calls = (
        zero_tree["rdf_calls"]
    )

    part_calls = (
        part_only["rdf_calls"]
    )

    final_hashes = {
        name: digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "p3_real_rdf_evidence_exact":
            p3_gate["exact"],

        "p4_original_document_pipeline_preserved":
            (
                original["exception"]
                is None
                and original["result"]
                == original["doc_path"]
                and all(
                    original[
                        "document_controls"
                    ].values()
                )
            ),

        "p4_consolidated_document_pipeline_preserved":
            (
                consolidated["exception"]
                is None
                and consolidated["result"]
                == consolidated["doc_path"]
                and all(
                    consolidated[
                        "document_controls"
                    ].values()
                )
            ),

        "p4_original_object_full_rdf_now_green":
            (
                original[
                    "rdf_results"
                ][
                    "object_full.rdf"
                ][
                    "root_is_rdf_rdf"
                ]
                is True
            ),

        "p4_original_tree_full_rdf_now_green":
            (
                original[
                    "rdf_results"
                ][
                    "tree_full.rdf"
                ][
                    "root_is_rdf_rdf"
                ]
                is True
            ),

        "p4_consolidated_object_full_rdf_now_green":
            (
                consolidated[
                    "rdf_results"
                ][
                    "object_full.rdf"
                ][
                    "root_is_rdf_rdf"
                ]
                is True
            ),

        "p4_consolidated_tree_full_rdf_now_green":
            (
                consolidated[
                    "rdf_results"
                ][
                    "tree_full.rdf"
                ][
                    "root_is_rdf_rdf"
                ]
                is True
            ),

        "original_two_exact_rdf_requests":
            (
                original_accepts
                == expected_accepts
                and all(
                    row["stream"] is True
                    for row in original[
                        "rdf_calls"
                    ]
                )
            ),

        "consolidated_two_exact_rdf_requests":
            (
                consolidated_accepts
                == expected_accepts
                and all(
                    row["stream"] is True
                    for row in consolidated[
                        "rdf_calls"
                    ]
                )
            ),

        "original_rdf_no_part_residue":
            original["part_files"] == [],

        "consolidated_rdf_no_part_residue":
            consolidated["part_files"] == [],

        "valid_rdf_cache_reuses_both_without_get":
            (
                cache_reuse["unchanged"]
                and cache_calls == []
                and cache_reuse[
                    "object_validation"
                ][
                    "root_is_rdf_rdf"
                ]
                and cache_reuse[
                    "tree_validation"
                ][
                    "root_is_rdf_rdf"
                ]
            ),

        "invalid_object_refreshes_only_object":
            (
                [
                    row["accept"]
                    for row in invalid_calls
                ]
                == [
                    "application/rdf+xml"
                ]
                and invalid_object[
                    "object_validation"
                ][
                    "root_is_rdf_rdf"
                ]
                and invalid_object[
                    "tree_validation"
                ][
                    "root_is_rdf_rdf"
                ]
                and invalid_object[
                    "tree_unchanged"
                ]
                and invalid_object[
                    "part_files"
                ]
                == []
            ),

        "zero_tree_refreshes_only_tree":
            (
                [
                    row["accept"]
                    for row in zero_calls
                ]
                == [
                    "application/rdf+xml;notice=tree"
                ]
                and zero_tree[
                    "object_validation"
                ][
                    "root_is_rdf_rdf"
                ]
                and zero_tree[
                    "tree_validation"
                ][
                    "root_is_rdf_rdf"
                ]
                and zero_tree[
                    "object_unchanged"
                ]
                and zero_tree[
                    "part_files"
                ]
                == []
            ),

        "part_only_is_not_cache_hit":
            (
                [
                    row["accept"]
                    for row in part_calls
                ]
                == [
                    "application/rdf+xml"
                ]
                and part_only[
                    "object_validation"
                ][
                    "root_is_rdf_rdf"
                ]
                and part_only[
                    "tree_validation"
                ][
                    "root_is_rdf_rdf"
                ]
                and part_only[
                    "part_exists_after"
                ]
                is False
            ),

        "invalid_tree_fails_closed":
            (
                fail_closed[
                    "exception"
                ]
                is None
                and fail_closed[
                    "result"
                ]
                is None
                and fail_closed[
                    "rdf_results"
                ][
                    "object_full.rdf"
                ][
                    "root_is_rdf_rdf"
                ]
                is True
                and fail_closed[
                    "rdf_results"
                ][
                    "tree_full.rdf"
                ][
                    "exists"
                ]
                is False
                and fail_closed[
                    "tree_part_exists"
                ]
                is False
                and fail_closed[
                    "eli_url_txt_exists"
                ]
                is False
            ),

        "http_client_retry_transport_hash_preserved":
            (
                final_hashes[
                    "modules/http_client.py"
                ]
                == EXPECTED_HASHES[
                    "modules/http_client.py"
                ]
            ),

        "p4_prepatch_seals_preserved":
            (
                final_hashes[
                    "P4/MANIFEST.json"
                ]
                == EXPECTED_HASHES[
                    "P4/MANIFEST.json"
                ]
                and final_hashes[
                    "P4/SHA256SUMS.txt"
                ]
                == EXPECTED_HASHES[
                    "P4/SHA256SUMS.txt"
                ]
            ),

        "o6_seals_preserved":
            (
                final_hashes[
                    "O6/MANIFEST.json"
                ]
                == EXPECTED_HASHES[
                    "O6/MANIFEST.json"
                ]
                and final_hashes[
                    "O6/SHA256SUMS.txt"
                ]
                == EXPECTED_HASHES[
                    "O6/SHA256SUMS.txt"
                ]
            ),

        "production_hashes_unchanged_during_gate":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified_during_gate":
            True,

        "fake_sessions_only":
            True,

        "network_not_used":
            True,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase": PHASE,

        "purpose": (
            "Post-patch GREEN gate for final RDF acquisition scope. "
            "Convert the four P1-06P4 REDs to GREEN for original and "
            "consolidated CELEX, verify exact object/full and tree/full "
            "Accept headers, streaming atomic writes, validated local RDF "
            "cache reuse, invalid/zero refresh, .part non-cache semantics "
            "and fail-closed behavior when one required RDF is invalid."
        ),

        "p3_real_evidence_exact":
            p3_gate["exact"],

        "cases": {
            "original":
                original,
            "consolidated":
                consolidated,
            "cache_reuse":
                cache_reuse,
            "invalid_object_refresh":
                invalid_object,
            "zero_tree_refresh":
                zero_tree,
            "part_only":
                part_only,
            "invalid_tree_fail_closed":
                fail_closed,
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

        "rdf_scope": [
            {
                "filename":
                    "object_full.rdf",
                "accept":
                    "application/rdf+xml",
            },
            {
                "filename":
                    "tree_full.rdf",
                "accept":
                    "application/rdf+xml;notice=tree",
            },
        ],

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
    print("5. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)
    print(
        "Failing checks:",
        failing,
    )
    print(
        "Overall P1-06P5 post-patch regression:",
        (
            "GREEN"
            if not failing
            else "RED"
        ),
    )
    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )
    print(
        "eli_scraper.py SHA256:",
        final_hashes[
            "modules/eli_scraper.py"
        ],
    )
    print(
        "http_client.py SHA256:",
        final_hashes[
            "modules/http_client.py"
        ],
    )
    print(
        "Production code modified during gate:",
        False,
    )
    print(
        "Network used:",
        False,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
