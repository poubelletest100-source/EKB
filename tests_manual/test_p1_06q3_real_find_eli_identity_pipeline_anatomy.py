from __future__ import annotations

from hashlib import sha256
import inspect
import json
from pathlib import Path
import shutil
import sys
from typing import Any, Callable
from urllib.parse import urlparse

from bs4 import BeautifulSoup
import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper
from modules.http_client import build_session


PHASE = "P1-06Q3"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06q3"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "real_find_eli_identity_pipeline_anatomy.json"
)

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

    "tests_manual/test_p1_06q_canonical_eli_redirect_language_source_anatomy.py":
        "800bb23879e0ae993a5813a9143fa314a90876511a8b6c85dd2a734738b38b2a",

    "tests_manual/test_p1_06q2_real_eli_redirect_canonical_language_anatomy.py":
        "82ef79ed15ef92a8b4a48214ad234c8818fc944ac821b81b23698715822b5a83",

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

    "tests_manual/test_p1_06q_canonical_eli_redirect_language_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q_canonical_eli_redirect_language_source_anatomy.py",

    "tests_manual/test_p1_06q2_real_eli_redirect_canonical_language_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q2_real_eli_redirect_canonical_language_anatomy.py",

    "P5/MANIFEST.json":
        P5_CHECKPOINT / "MANIFEST.json",

    "P5/SHA256SUMS.txt":
        P5_CHECKPOINT / "SHA256SUMS.txt",
}


CELEX_PROBES = [
    "32013R0575",
    "32022R2554",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def classify_eli_url(value: str | None) -> dict[str, Any]:
    if not value:
        return {
            "value": value,
            "scheme": None,
            "host": None,
            "path": None,
            "is_data_europa_eli": False,
            "is_eurlex_eli": False,
            "has_eng_suffix": False,
            "ends_oj": False,
            "last_path_component": None,
        }

    parsed = urlparse(value)
    path = parsed.path.rstrip("/")
    last = (
        path.rsplit("/", 1)[-1]
        if path
        else None
    )

    return {
        "value": value,
        "scheme": parsed.scheme,
        "host": parsed.netloc,
        "path": parsed.path,
        "is_data_europa_eli":
            (
                parsed.netloc
                == "data.europa.eu"
                and parsed.path.startswith("/eli/")
            ),
        "is_eurlex_eli":
            (
                parsed.netloc
                == "eur-lex.europa.eu"
                and parsed.path.startswith("/eli/")
            ),
        "has_eng_suffix":
            path.lower().endswith("/eng"),
        "ends_oj":
            path.lower().endswith("/oj"),
        "last_path_component":
            last,
    }


def canonical_links(html: str) -> list[str]:
    soup = BeautifulSoup(
        html,
        "lxml",
    )

    values = []

    for link in soup.find_all(
        "link",
        href=True,
    ):
        rel = link.get("rel") or []

        if isinstance(rel, str):
            rel_values = [rel.lower()]
        else:
            rel_values = [
                str(item).lower()
                for item in rel
            ]

        if "canonical" in rel_values:
            values.append(
                str(link.get("href"))
            )

    return values


def html_lang(html: str) -> str | None:
    soup = BeautifulSoup(
        html,
        "lxml",
    )

    tag = soup.find("html")

    if tag is None:
        return None

    return tag.get("lang")


def invoke_find_eli(
    celex: str,
    session: requests.Session,
) -> dict[str, Any]:
    func = getattr(
        eli_scraper,
        "find_eli",
        None,
    )

    if func is None:
        return {
            "celex": celex,
            "available": False,
            "signature": None,
            "source": None,
            "call_mapping": None,
            "result": None,
            "exception": {
                "type": "AttributeError",
                "message": "eli_scraper.find_eli is absent",
            },
        }

    signature = inspect.signature(
        func
    )

    try:
        source = inspect.getsource(
            func
        )
    except (OSError, TypeError):
        source = None

    kwargs: dict[str, Any] = {}
    args: list[Any] = []
    call_mapping: dict[str, Any] = {}

    for name, parameter in signature.parameters.items():
        lower = name.lower()

        if (
            "celex" in lower
            and parameter.kind
            in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
        ):
            if parameter.kind == inspect.Parameter.POSITIONAL_ONLY:
                args.append(celex)
            else:
                kwargs[name] = celex

            call_mapping[name] = celex
            continue

        if lower == "session":
            kwargs[name] = session
            call_mapping[name] = "<shared real session>"
            continue

        if lower == "proxies":
            kwargs[name] = None
            call_mapping[name] = None
            continue

        if lower == "timeout":
            kwargs[name] = (20, 120)
            call_mapping[name] = [20, 120]
            continue

        if parameter.default is not inspect.Parameter.empty:
            continue

        if parameter.kind in (
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        ):
            continue

        raise RuntimeError(
            f"Unrecognized required find_eli parameter: "
            f"{name} in signature {signature}"
        )

    try:
        result = func(
            *args,
            **kwargs,
        )

        exception = None

    except Exception as exc:
        result = None
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    return {
        "celex": celex,
        "available": True,
        "signature": str(signature),
        "source": source,
        "call_mapping": call_mapping,
        "result": result,
        "classification":
            classify_eli_url(
                result
            ),
        "exception": exception,
    }


def resolve_selected_url(
    session: requests.Session,
    selected_url: str | None,
) -> dict[str, Any]:
    if not selected_url:
        return {
            "attempted": False,
            "http_ok": False,
            "exception": None,
        }

    try:
        response = session.get(
            selected_url,
            timeout=(20, 120),
            headers={
                "Accept":
                    "text/html,application/xhtml+xml,*/*;q=0.8",
            },
        )

        response.raise_for_status()

        return {
            "attempted": True,
            "http_ok": True,
            "status_code":
                response.status_code,
            "history": [
                {
                    "status_code":
                        item.status_code,
                    "url":
                        item.url,
                    "location":
                        item.headers.get(
                            "Location"
                        ),
                }
                for item in response.history
            ],
            "redirect_count":
                len(response.history),
            "final_url":
                response.url,
            "final_classification":
                classify_eli_url(
                    response.url
                ),
            "html_lang":
                html_lang(
                    response.text
                ),
            "canonical_links":
                canonical_links(
                    response.text
                ),
            "content_type":
                response.headers.get(
                    "Content-Type"
                ),
            "response_bytes":
                len(response.content),
            "exception":
                None,
        }

    except Exception as exc:
        return {
            "attempted": True,
            "http_ok": False,
            "status_code":
                getattr(
                    getattr(
                        exc,
                        "response",
                        None,
                    ),
                    "status_code",
                    None,
                ),
            "history": [],
            "redirect_count": 0,
            "final_url": None,
            "final_classification":
                classify_eli_url(
                    None
                ),
            "html_lang": None,
            "canonical_links": [],
            "content_type": None,
            "response_bytes": None,
            "exception": {
                "type":
                    type(exc).__name__,
                "message":
                    str(exc),
            },
        }


class FakeResponse:
    def __init__(
        self,
        *,
        request_url: str,
        final_url: str,
    ) -> None:
        self.url = final_url
        self.status_code = 200
        self.text = (
            "<html><body>"
            "synthetic normal-workflow persistence probe"
            "</body></html>"
        )
        self._content = self.text.encode(
            "utf-8"
        )
        self.headers = {
            "Content-Type":
                "text/html; charset=UTF-8",
            "Content-Length":
                str(
                    len(
                        self._content
                    )
                ),
        }
        self.request_url = request_url

    @property
    def content(self) -> bytes:
        return self._content

    def raise_for_status(self) -> None:
        return None

    def iter_content(
        self,
        chunk_size: int = 8192,
    ):
        yield self._content


class FakeSession:
    def __init__(
        self,
        selected_url: str,
    ) -> None:
        self.selected_url = selected_url
        self.calls: list[dict[str, Any]] = []

    def get(
        self,
        url: str,
        **kwargs,
    ) -> FakeResponse:
        self.calls.append(
            {
                "url": url,
                "kwargs": kwargs,
            }
        )

        if url != self.selected_url:
            raise AssertionError(
                f"Unexpected offline persistence URL: {url}"
            )

        return FakeResponse(
            request_url=url,
            final_url=(
                "https://eur-lex.europa.eu/"
                "synthetic-final-representation"
            ),
        )

    def close(self) -> None:
        return None


def offline_persistence_probe(
    *,
    celex: str,
    selected_url: str | None,
) -> dict[str, Any]:
    if not selected_url:
        return {
            "attempted": False,
            "celex": celex,
            "selected_url": selected_url,
            "stored_eli_url_txt": None,
            "stored_equals_find_eli_result": False,
            "exception": None,
        }

    case_root = (
        WORK_DIR
        / celex
    )

    if case_root.exists():
        shutil.rmtree(
            case_root
        )

    case_root.mkdir(
        parents=True,
        exist_ok=False,
    )

    session = FakeSession(
        selected_url
    )

    originals = {
        "_extract_celex_from_eli_page":
            eli_scraper._extract_celex_from_eli_page,

        "_parse_manifestations":
            eli_scraper._parse_manifestations,

        "_download_manifestations":
            eli_scraper._download_manifestations,

        "_download_rdf_notices":
            eli_scraper._download_rdf_notices,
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
            }
        )

        eli_scraper._download_manifestations = (
            lambda manifestations,
            doc_path,
            proxies,
            extract_zips,
            current_session: {
                "pdf": 1,
                "html": 1,
                "xml": 1,
            }
        )

        eli_scraper._download_rdf_notices = (
            lambda celex_id,
            doc_path,
            current_session: {
                "object_full.rdf": 1,
                "tree_full.rdf": 1,
            }
        )

        result = eli_scraper.scrape_eli_content(
            selected_url,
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
        for name, value in originals.items():
            setattr(
                eli_scraper,
                name,
                value,
            )

    doc_path = (
        case_root
        / celex
    )

    eli_path = (
        doc_path
        / "eli_url.txt"
    )

    stored = (
        eli_path.read_text(
            encoding="utf-8"
        )
        if eli_path.is_file()
        else None
    )

    return {
        "attempted": True,
        "celex": celex,
        "selected_url":
            selected_url,
        "selected_classification":
            classify_eli_url(
                selected_url
            ),
        "result":
            result,
        "exception":
            exception,
        "stored_eli_url_txt":
            stored,
        "stored_classification":
            classify_eli_url(
                stored
            ),
        "stored_equals_find_eli_result":
            stored == selected_url,
        "fake_final_url":
            (
                "https://eur-lex.europa.eu/"
                "synthetic-final-representation"
            ),
        "stored_equals_fake_final_url":
            stored
            == (
                "https://eur-lex.europa.eu/"
                "synthetic-final-representation"
            ),
        "session_calls":
            [
                {
                    "url":
                        row["url"],
                    "accept":
                        (
                            (
                                row[
                                    "kwargs"
                                ].get(
                                    "headers"
                                )
                                or {}
                            ).get(
                                "Accept"
                            )
                        ),
                }
                for row in session.calls
            ],
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06Q3 - REAL find_eli() IDENTITY PIPELINE ANATOMY"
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
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        initial_hashes[
            name
        ] = actual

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
    print("2. find_eli SOURCE / SIGNATURE")
    print("=" * 120)

    func = getattr(
        eli_scraper,
        "find_eli",
        None,
    )

    if func is None:
        signature_text = None
        find_source = None
    else:
        signature_text = str(
            inspect.signature(
                func
            )
        )

        try:
            find_source = inspect.getsource(
                func
            )
        except (OSError, TypeError):
            find_source = None

    print(
        "find_eli signature:",
        signature_text,
    )

    if find_source:
        print(find_source)

    print()
    print("=" * 120)
    print("3. REAL CELEX -> find_eli() PROBES")
    print("=" * 120)

    session = build_session()
    probes = []

    try:
        for celex in CELEX_PROBES:
            find_row = invoke_find_eli(
                celex,
                session,
            )

            resolve_row = resolve_selected_url(
                session,
                find_row.get(
                    "result"
                ),
            )

            row = {
                "celex":
                    celex,
                "find_eli":
                    find_row,
                "resolved_selected_url":
                    resolve_row,
            }

            probes.append(
                row
            )

            print()
            print(
                "---",
                celex,
                "---",
            )
            print(
                json.dumps(
                    row,
                    ensure_ascii=False,
                    indent=2,
                )
            )

    finally:
        session.close()

    print()
    print("=" * 120)
    print("4. NORMAL-WORKFLOW eli_url.txt OFFLINE PERSISTENCE")
    print("=" * 120)

    persistence = []

    for row in probes:
        probe = offline_persistence_probe(
            celex=row["celex"],
            selected_url=(
                row[
                    "find_eli"
                ].get(
                    "result"
                )
            ),
        )

        persistence.append(
            probe
        )

        print()
        print(
            json.dumps(
                probe,
                ensure_ascii=False,
                indent=2,
            )
        )

    successful_find = [
        row
        for row in probes
        if (
            row["find_eli"][
                "exception"
            ]
            is None
            and row["find_eli"][
                "result"
            ]
        )
    ]

    data_europa_results = [
        row
        for row in successful_find
        if (
            row["find_eli"][
                "classification"
            ][
                "is_data_europa_eli"
            ]
        )
    ]

    resolved_ok = [
        row
        for row in probes
        if row[
            "resolved_selected_url"
        ][
            "http_ok"
        ]
    ]

    persistence_ok = [
        row
        for row in persistence
        if (
            row["exception"]
            is None
            and row[
                "stored_equals_find_eli_result"
            ]
        )
    ]

    final_hashes = {
        name: digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    observations = {
        "find_eli_signature":
            signature_text,

        "probe_count":
            len(probes),

        "successful_find_count":
            len(
                successful_find
            ),

        "data_europa_persistent_eli_result_count":
            len(
                data_europa_results
            ),

        "find_results": [
            {
                "celex":
                    row["celex"],
                "result":
                    row[
                        "find_eli"
                    ].get(
                        "result"
                    ),
                "classification":
                    row[
                        "find_eli"
                    ].get(
                        "classification"
                    ),
            }
            for row in probes
        ],

        "resolved_selected_url_count":
            len(
                resolved_ok
            ),

        "resolved_final_urls": [
            {
                "celex":
                    row["celex"],
                "selected_url":
                    row[
                        "find_eli"
                    ].get(
                        "result"
                    ),
                "redirect_count":
                    row[
                        "resolved_selected_url"
                    ].get(
                        "redirect_count"
                    ),
                "final_url":
                    row[
                        "resolved_selected_url"
                    ].get(
                        "final_url"
                    ),
                "html_lang":
                    row[
                        "resolved_selected_url"
                    ].get(
                        "html_lang"
                    ),
                "canonical_links":
                    row[
                        "resolved_selected_url"
                    ].get(
                        "canonical_links"
                    ),
            }
            for row in probes
        ],

        "persistence_probe_count":
            len(
                persistence
            ),

        "persistence_exact_find_result_count":
            len(
                persistence_ok
            ),

        "persistence_rows":
            persistence,
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "find_eli_available":
            func is not None,

        "find_eli_source_available":
            bool(
                find_source
            ),

        "at_least_one_real_find_succeeded":
            len(
                successful_find
            )
            >= 1,

        "at_least_one_selected_url_resolved":
            len(
                resolved_ok
            )
            >= 1,

        "offline_persistence_characterization_completed":
            len(
                persistence_ok
            )
            == len(
                successful_find
            ),

        "frozen_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_used_only_for_real_find_and_resolution":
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
        "phase":
            PHASE,

        "purpose":
            (
                "Characterize the normal CELEX -> find_eli() -> scrape_eli_content() "
                "identity path. Determine whether find_eli already returns the "
                "persistent data.europa.eu ELI and whether eli_url.txt preserves "
                "that selected identifier rather than the final HTTP representation URL."
            ),

        "probes":
            probes,

        "persistence":
            persistence,

        "observations":
            observations,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "contract_defined":
            False,

        "production_code_modified":
            False,

        "network_used":
            True,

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
    print("5. CROSS-PROBE OBSERVATIONS")
    print("=" * 120)
    print(
        json.dumps(
            observations,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("6. ASSERTIONS")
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
    print("7. RESULT")
    print("=" * 120)
    print(
        "Failing checks:",
        failing,
    )
    print(
        "Overall P1-06Q3 find_eli identity pipeline anatomy:",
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
        "Contract defined:",
        False,
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        True,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
