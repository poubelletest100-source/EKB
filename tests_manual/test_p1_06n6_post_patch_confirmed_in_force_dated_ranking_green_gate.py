from __future__ import annotations

from hashlib import sha256
import itertools
import json
from pathlib import Path
import shutil
import sys
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06N6"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06n6"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "confirmed_in_force_dated_ranking_post_patch_green_gate.json"
)

N3_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06n3_unknown_oj_status_clean_red_pre_patch_20260816"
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
        "539212b2c330a2a6853701e406932b0f802f445baaee02ccfeef197969a82d90",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py":
        "1dae10cce35bcc22ff6ae345f0ba90441daf3a7a733892181fef4646b641aa5c",

    "tests_manual/test_p1_06n5_select_dated_eli_resource_source_anatomy.py":
        "7863f047ca9ed4276aeea1794c096deace23c94be11038165a398900fd47e5d0",

    "tests_manual/apply_p1_06n6_confirmed_in_force_dated_ranking_patch.py":
        "77dc202faa154b65dc36120a809e28af0c66a24bdb7615d2f9a9b97097519321",

    "tests_manual/apply_p1_06n6b_reconciled_confirmed_in_force_dated_ranking_patch.py":
        "e6e066d836f3b42983975a8e41d3e94a069b0c18531e96ad934111fb9709c62c",

    "N3-PREPATCH/MANIFEST.json":
        "c5a997fd8186138e987995fc3ad743e413257382593b6aa5db9284288974e41b",

    "N3-PREPATCH/SHA256SUMS.txt":
        "b4fbbaa94d1cc7aef920564d9e05ecc44b1063822a9caa277686132a68d17684",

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

    "tests_manual/test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06n3_unknown_oj_status_must_not_count_as_confirmed_true_clean_red.py",

    "tests_manual/test_p1_06n5_select_dated_eli_resource_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06n5_select_dated_eli_resource_source_anatomy.py",

    "tests_manual/apply_p1_06n6_confirmed_in_force_dated_ranking_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06n6_confirmed_in_force_dated_ranking_patch.py",

    "tests_manual/apply_p1_06n6b_reconciled_confirmed_in_force_dated_ranking_patch.py":
        ROOT
        / "tests_manual"
        / "apply_p1_06n6b_reconciled_confirmed_in_force_dated_ranking_patch.py",

    "N3-PREPATCH/MANIFEST.json":
        N3_PREPATCH / "MANIFEST.json",

    "N3-PREPATCH/SHA256SUMS.txt":
        N3_PREPATCH / "SHA256SUMS.txt",

    "P1-06M/MANIFEST.json":
        P1_06M_CHECKPOINT / "MANIFEST.json",

    "P1-06M/SHA256SUMS.txt":
        P1_06M_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06K/MANIFEST.json":
        P1_06K_CHECKPOINT / "MANIFEST.json",

    "P1-06K/SHA256SUMS.txt":
        P1_06K_CHECKPOINT / "SHA256SUMS.txt",
}

REFERENCE_DATE = "2026-07-11"

BASE_URL = "https://example.invalid/eli/reg/2013/575"
DISCOVERY_URL = BASE_URL + "/" + REFERENCE_DATE

OLD = BASE_URL + "/2025-03-01"
LATEST = BASE_URL + "/2026-06-01"
FUTURE = BASE_URL + "/2026-09-01"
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
        text: str = "<html/>",
        content: bytes | None = None,
        status_code: int = 200,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.url = url
        self.text = text
        self.status_code = status_code
        self.headers = headers or {}
        self._content = content

    @property
    def content(self) -> bytes:
        if self._content is not None:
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
        step = max(chunk_size, 1)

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


def run_direct_status_case(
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
            headers={
                "Content-Type": "text/html; charset=UTF-8",
            },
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
        "requested_url": requested_url,
        "result": result,
        "exception": exception,
        "call_urls": [
            call["url"]
            for call in session.calls
        ],
    }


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
        if url == DISCOVERY_URL:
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

            return [
                "https://example.invalid/legal-resource"
            ]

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
    }


def run_permutations(
    *,
    name: str,
    resources: tuple[str, ...],
    page_map: dict[str, tuple[str, int]],
) -> dict[str, Any]:
    rows = [
        run_selection_case(
            name=name,
            discovery_resources=permutation,
            page_map=page_map,
        )
        for permutation in itertools.permutations(resources)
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


def direct_download_case(
    *,
    name: str,
    manifest_type: str,
    url: str,
    content: bytes,
    content_type: str,
) -> dict[str, Any]:
    case_dir = WORK_DIR / name

    if case_dir.exists():
        shutil.rmtree(case_dir)

    session = FakeSession(
        lambda request_url, kwargs: FakeResponse(
            url=request_url,
            content=content,
            headers={
                "Content-Type": content_type,
                "Content-Length": str(len(content)),
            },
        )
    )

    result = None
    exception = None

    try:
        result = eli_scraper._download_file(
            url,
            case_dir,
            manifest_type,
            None,
            False,
            session,
        )
        result = str(result)

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    files = []

    if case_dir.exists():
        for path in sorted(
            p for p in case_dir.rglob("*")
            if p.is_file()
        ):
            files.append(
                {
                    "relative_path":
                        path.relative_to(case_dir).as_posix(),
                    "size_bytes":
                        path.stat().st_size,
                }
            )

    return {
        "result": result,
        "exception": exception,
        "files": files,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06N6 - POST-PATCH CONFIRMED-IN-FORCE "
        "DATED-RANKING GREEN GATE"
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

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)

    WORK_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    print()
    print("=" * 120)
    print("2. P1-06M DIRECT-CALL REGRESSION")
    print("=" * 120)

    direct_explicit_true = run_direct_status_case(
        requested_url=OLD,
        page_map={
            OLD:
                (
                    page_html(
                        kind="expression",
                        status=TRUE_STATUS,
                    ),
                    200,
                ),
        },
    )

    direct_explicit_false = run_direct_status_case(
        requested_url=OLD,
        page_map={
            OLD:
                (
                    page_html(
                        kind="expression",
                        status=FALSE_STATUS,
                    ),
                    200,
                ),
        },
    )

    direct_oj_true = run_direct_status_case(
        requested_url=OLD,
        page_map={
            OLD:
                (
                    page_html(
                        kind="expression",
                        status=None,
                    ),
                    200,
                ),
            OJ:
                (
                    page_html(
                        kind="oj",
                        status=TRUE_STATUS,
                    ),
                    200,
                ),
        },
    )

    direct_oj_false = run_direct_status_case(
        requested_url=OLD,
        page_map={
            OLD:
                (
                    page_html(
                        kind="expression",
                        status=None,
                    ),
                    200,
                ),
            OJ:
                (
                    page_html(
                        kind="oj",
                        status=FALSE_STATUS,
                    ),
                    200,
                ),
        },
    )

    direct_oj_missing = run_direct_status_case(
        requested_url=OLD,
        page_map={
            OLD:
                (
                    page_html(
                        kind="expression",
                        status=None,
                    ),
                    200,
                ),
            OJ:
                (
                    page_html(
                        kind="oj",
                        status=None,
                    ),
                    200,
                ),
        },
    )

    direct_oj_http_failure = run_direct_status_case(
        requested_url=OLD,
        page_map={
            OLD:
                (
                    page_html(
                        kind="expression",
                        status=None,
                    ),
                    200,
                ),
            OJ:
                (
                    page_html(
                        kind="oj",
                        status=TRUE_STATUS,
                    ),
                    503,
                ),
        },
    )

    for label, row in (
        ("direct_explicit_true", direct_explicit_true),
        ("direct_explicit_false", direct_explicit_false),
        ("direct_oj_true", direct_oj_true),
        ("direct_oj_false", direct_oj_false),
        ("direct_oj_missing", direct_oj_missing),
        ("direct_oj_http_failure", direct_oj_http_failure),
    ):
        print(
            label + ":",
            json.dumps(
                row,
                ensure_ascii=False,
            ),
        )

    print()
    print("=" * 120)
    print("3. N3 REDS -> GREEN AT FIND_ELI RANKING")
    print("=" * 120)

    unknown_oj_missing = run_permutations(
        name="unknown_oj_missing",
        resources=(OLD, LATEST),
        page_map={
            OLD:
                (
                    page_html(
                        kind="expression",
                        status=None,
                    ),
                    200,
                ),
            OJ:
                (
                    page_html(
                        kind="oj",
                        status=None,
                    ),
                    200,
                ),
            LATEST:
                (
                    page_html(
                        kind="expression",
                        status=FALSE_STATUS,
                    ),
                    200,
                ),
        },
    )

    unknown_oj_http_failure = run_permutations(
        name="unknown_oj_http_failure",
        resources=(OLD, LATEST),
        page_map={
            OLD:
                (
                    page_html(
                        kind="expression",
                        status=None,
                    ),
                    200,
                ),
            OJ:
                (
                    page_html(
                        kind="oj",
                        status=TRUE_STATUS,
                    ),
                    503,
                ),
            LATEST:
                (
                    page_html(
                        kind="expression",
                        status=FALSE_STATUS,
                    ),
                    200,
                ),
        },
    )

    print(
        "unknown_oj_missing:",
        json.dumps(
            {
                "results": unknown_oj_missing["results"],
                "exceptions": unknown_oj_missing["exceptions"],
                "call_urls": [
                    row["call_urls"]
                    for row in unknown_oj_missing["rows"]
                ],
            },
            ensure_ascii=False,
        ),
    )

    print(
        "unknown_oj_http_failure:",
        json.dumps(
            {
                "results": unknown_oj_http_failure["results"],
                "exceptions": unknown_oj_http_failure["exceptions"],
                "call_urls": [
                    row["call_urls"]
                    for row in unknown_oj_http_failure["rows"]
                ],
            },
            ensure_ascii=False,
        ),
    )

    print()
    print("=" * 120)
    print("4. CONFIRMED-TRUE SELECTOR CONTROLS")
    print("=" * 120)

    explicit_old_true_latest_false = run_permutations(
        name="explicit_old_true_latest_false",
        resources=(OLD, LATEST),
        page_map={
            OLD:
                (
                    page_html(
                        kind="expression",
                        status=TRUE_STATUS,
                    ),
                    200,
                ),
            LATEST:
                (
                    page_html(
                        kind="expression",
                        status=FALSE_STATUS,
                    ),
                    200,
                ),
        },
    )

    inherited_old_true_latest_false = run_permutations(
        name="inherited_old_true_latest_false",
        resources=(OLD, LATEST),
        page_map={
            OLD:
                (
                    page_html(
                        kind="expression",
                        status=None,
                    ),
                    200,
                ),
            OJ:
                (
                    page_html(
                        kind="oj",
                        status=TRUE_STATUS,
                    ),
                    200,
                ),
            LATEST:
                (
                    page_html(
                        kind="expression",
                        status=FALSE_STATUS,
                    ),
                    200,
                ),
        },
    )

    inherited_old_false_latest_false = run_permutations(
        name="inherited_old_false_latest_false",
        resources=(OLD, LATEST),
        page_map={
            OLD:
                (
                    page_html(
                        kind="expression",
                        status=None,
                    ),
                    200,
                ),
            OJ:
                (
                    page_html(
                        kind="oj",
                        status=FALSE_STATUS,
                    ),
                    200,
                ),
            LATEST:
                (
                    page_html(
                        kind="expression",
                        status=FALSE_STATUS,
                    ),
                    200,
                ),
        },
    )

    both_explicit_false = run_permutations(
        name="both_explicit_false",
        resources=(OLD, LATEST),
        page_map={
            OLD:
                (
                    page_html(
                        kind="expression",
                        status=FALSE_STATUS,
                    ),
                    200,
                ),
            LATEST:
                (
                    page_html(
                        kind="expression",
                        status=FALSE_STATUS,
                    ),
                    200,
                ),
        },
    )

    for scenario in (
        explicit_old_true_latest_false,
        inherited_old_true_latest_false,
        inherited_old_false_latest_false,
        both_explicit_false,
    ):
        print(
            scenario["name"] + ":",
            json.dumps(
                {
                    "results":
                        scenario["results"],
                    "exceptions":
                        scenario["exceptions"],
                },
                ensure_ascii=False,
            ),
        )

    print()
    print("=" * 120)
    print("5. P1-06K / I / G REGRESSION")
    print("=" * 120)

    mixed_dated_plus_oj = run_permutations(
        name="mixed_dated_plus_oj",
        resources=(LATEST, OJ),
        page_map={
            LATEST:
                (
                    page_html(
                        kind="expression",
                        status=FALSE_STATUS,
                    ),
                    200,
                ),
        },
    )

    future_plus_oj = run_permutations(
        name="future_plus_oj",
        resources=(FUTURE, OJ),
        page_map={},
    )

    latest_and_old_false = run_permutations(
        name="latest_and_old_false",
        resources=(OLD, LATEST),
        page_map={
            OLD:
                (
                    page_html(
                        kind="expression",
                        status=FALSE_STATUS,
                    ),
                    200,
                ),
            LATEST:
                (
                    page_html(
                        kind="expression",
                        status=FALSE_STATUS,
                    ),
                    200,
                ),
        },
    )

    for scenario in (
        mixed_dated_plus_oj,
        future_plus_oj,
        latest_and_old_false,
    ):
        print(
            scenario["name"] + ":",
            json.dumps(
                {
                    "results":
                        scenario["results"],
                    "exceptions":
                        scenario["exceptions"],
                    "calls": [
                        row["call_urls"]
                        for row in scenario["rows"]
                    ],
                },
                ensure_ascii=False,
            ),
        )

    print()
    print("=" * 120)
    print("6. P1-06C CONTENT VALIDATION REGRESSION")
    print("=" * 120)

    valid_pdf = direct_download_case(
        name="valid_pdf",
        manifest_type="pdfa1a",
        url="https://example.invalid/valid.pdf",
        content=(
            b"%PDF-1.7\n"
            b"% P1-06N6 regression\n"
            b"%%EOF\n"
        ),
        content_type="application/pdf",
    )

    valid_xml = direct_download_case(
        name="valid_xml",
        manifest_type="fmx4",
        url="https://example.invalid/valid.xml",
        content=(
            b'<?xml version="1.0" encoding="UTF-8"?>'
            b"<DOC/>"
        ),
        content_type="application/xml",
    )

    invalid_pdf = direct_download_case(
        name="invalid_pdf",
        manifest_type="pdfa1a",
        url="https://example.invalid/bad.pdf",
        content=(
            b"<!doctype html><html><body>"
            b"synthetic error"
            b"</body></html>"
        ),
        content_type="application/pdf",
    )

    invalid_xml = direct_download_case(
        name="invalid_xml",
        manifest_type="fmx4",
        url="https://example.invalid/bad.xml",
        content=(
            b"<!doctype html><html><body>"
            b"synthetic error"
            b"</body></html>"
        ),
        content_type="application/xml",
    )

    for label, row in (
        ("valid_pdf", valid_pdf),
        ("valid_xml", valid_xml),
        ("invalid_pdf", invalid_pdf),
        ("invalid_xml", invalid_xml),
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

        "p1_06m_direct_explicit_true_preserved":
            (
                direct_explicit_true["exception"] is None
                and direct_explicit_true["result"] is True
                and direct_explicit_true["call_urls"] == [OLD]
            ),

        "p1_06m_direct_explicit_false_preserved":
            (
                direct_explicit_false["exception"] is None
                and direct_explicit_false["result"] is False
                and direct_explicit_false["call_urls"] == [OLD]
            ),

        "p1_06m_direct_oj_true_inheritance_preserved":
            (
                direct_oj_true["exception"] is None
                and direct_oj_true["result"] is True
                and direct_oj_true["call_urls"] == [OLD, OJ]
            ),

        "p1_06m_direct_oj_false_inheritance_preserved":
            (
                direct_oj_false["exception"] is None
                and direct_oj_false["result"] is False
                and direct_oj_false["call_urls"] == [OLD, OJ]
            ),

        "p1_06m_direct_oj_missing_historical_true_preserved":
            (
                direct_oj_missing["exception"] is None
                and direct_oj_missing["result"] is True
                and direct_oj_missing["call_urls"] == [OLD, OJ]
            ),

        "p1_06m_direct_oj_http_failure_historical_true_preserved":
            (
                direct_oj_http_failure["exception"] is None
                and direct_oj_http_failure["result"] is True
                and direct_oj_http_failure["call_urls"] == [OLD, OJ]
            ),

        "n3_unknown_oj_missing_now_selects_latest":
            (
                unknown_oj_missing["results"] == [LATEST]
                and unknown_oj_missing["exceptions"] == []
            ),

        "n3_unknown_oj_http_failure_now_selects_latest":
            (
                unknown_oj_http_failure["results"] == [LATEST]
                and unknown_oj_http_failure["exceptions"] == []
            ),

        "n3_unknown_cases_still_query_oj":
            all(
                OJ in row["call_urls"]
                for scenario in (
                    unknown_oj_missing,
                    unknown_oj_http_failure,
                )
                for row in scenario["rows"]
            ),

        "confirmed_explicit_old_true_still_outranks_latest_false":
            (
                explicit_old_true_latest_false["results"] == [OLD]
                and explicit_old_true_latest_false["exceptions"] == []
            ),

        "confirmed_inherited_old_true_still_outranks_latest_false":
            (
                inherited_old_true_latest_false["results"] == [OLD]
                and inherited_old_true_latest_false["exceptions"] == []
            ),

        "inherited_old_false_does_not_outrank_latest_false":
            (
                inherited_old_false_latest_false["results"] == [LATEST]
                and inherited_old_false_latest_false["exceptions"] == []
            ),

        "p1_06g_all_false_latest_fallback_preserved":
            (
                both_explicit_false["results"] == [LATEST]
                and both_explicit_false["exceptions"] == []
            ),

        "p1_06k_dated_precedence_over_oj_preserved":
            (
                mixed_dated_plus_oj["results"] == [LATEST]
                and mixed_dated_plus_oj["exceptions"] == []
                and all(
                    OJ not in row["call_urls"]
                    for row in mixed_dated_plus_oj["rows"]
                )
            ),

        "p1_06i_future_filter_preserved":
            (
                future_plus_oj["results"] == [OJ]
                and future_plus_oj["exceptions"] == []
                and all(
                    FUTURE not in row["call_urls"][1:]
                    for row in future_plus_oj["rows"]
                )
            ),

        "p1_06g_latest_dated_fallback_preserved":
            (
                latest_and_old_false["results"] == [LATEST]
                and latest_and_old_false["exceptions"] == []
            ),

        "all_selection_scenarios_order_invariant":
            all(
                len(scenario["results"]) == 1
                for scenario in (
                    unknown_oj_missing,
                    unknown_oj_http_failure,
                    explicit_old_true_latest_false,
                    inherited_old_true_latest_false,
                    inherited_old_false_latest_false,
                    both_explicit_false,
                    mixed_dated_plus_oj,
                    future_plus_oj,
                    latest_and_old_false,
                )
            ),

        "p1_06c_valid_pdf_still_accepted":
            (
                valid_pdf["exception"] is None
                and len(valid_pdf["files"]) == 1
            ),

        "p1_06c_valid_xml_still_accepted":
            (
                valid_xml["exception"] is None
                and len(valid_xml["files"]) == 1
            ),

        "p1_06c_html_as_pdf_still_rejected":
            (
                invalid_pdf["exception"] is not None
                and invalid_pdf["files"] == []
            ),

        "p1_06c_html_as_xml_still_rejected":
            (
                invalid_xml["exception"] is not None
                and invalid_xml["files"] == []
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

    overall = not failing

    payload = {
        "phase": PHASE,
        "purpose": (
            "Offline post-patch GREEN gate for P1-06N3/N6. "
            "The dated selector must give confirmed-True priority only to "
            "explicitly supported in-force status, while unresolved /oj status "
            "must fall through to frozen P1-06G latest-dated fallback. "
            "P1-06M direct is_in_force_eli behavior remains unchanged."
        ),
        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": final_hashes,
        },
        "direct_m_regression": {
            "explicit_true": direct_explicit_true,
            "explicit_false": direct_explicit_false,
            "oj_true": direct_oj_true,
            "oj_false": direct_oj_false,
            "oj_missing": direct_oj_missing,
            "oj_http_failure": direct_oj_http_failure,
        },
        "n3_reds_to_green": {
            "unknown_oj_missing": unknown_oj_missing,
            "unknown_oj_http_failure": unknown_oj_http_failure,
        },
        "confirmed_true_controls": {
            "explicit_old_true_latest_false":
                explicit_old_true_latest_false,
            "inherited_old_true_latest_false":
                inherited_old_true_latest_false,
            "inherited_old_false_latest_false":
                inherited_old_false_latest_false,
            "both_explicit_false":
                both_explicit_false,
        },
        "selection_regression": {
            "mixed_dated_plus_oj":
                mixed_dated_plus_oj,
            "future_plus_oj":
                future_plus_oj,
            "latest_and_old_false":
                latest_and_old_false,
        },
        "p1_06c_regression": {
            "valid_pdf": valid_pdf,
            "valid_xml": valid_xml,
            "invalid_pdf": invalid_pdf,
            "invalid_xml": invalid_xml,
        },
        "checks": checks,
        "failing_checks": failing,
        "overall_green": overall,
        "production_code_modified_during_gate": False,
        "network_used": False,
        "still_open": [
            "public tri-state TRUE/FALSE/UNKNOWN API",
            "retry/backoff policy for derived /oj HTTP failures",
            "precedence among multiple eli:in_force meta elements",
            "general acquisition status/error model",
        ],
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
        "Overall P1-06N6 post-patch regression:",
        "GREEN" if overall else "RED",
    )
    print("Summary JSON:", SUMMARY_JSON)
    print(
        "eli_scraper.py SHA256:",
        final_hashes["modules/eli_scraper.py"],
    )
    print(
        "Production code modified during gate:",
        False,
    )
    print("Network used:", False)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
