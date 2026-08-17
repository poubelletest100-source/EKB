from __future__ import annotations

"""
P1-06X15B — CLEAN RED — ELI-AUTHORITATIVE STORAGE CELEX CONTRACT

Deterministic offline RED derived from X15A.

Required product contract:
- when the selected persistent ELI URL encodes a legal identity, the physical
  acquisition folder MUST use that ELI-derived CELEX identity;
- eli:id_local from the landing page is not authoritative when it conflicts;
- normal matching metadata must remain unchanged;
- no external network and no production corpus writes.

Current expected RED:
- Decision 2014/77 selected ELI -> 32014D0077
  landing eli:id_local          -> 22014D0077
  expected physical folder      -> 32014D0077
  current product folder        -> 22014D0077
"""

from hashlib import sha256
import inspect
from pathlib import Path
import shutil
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


EXPECTED_HASHES = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "2cfc63b91095567579e623d4ab9a7c75528804774fab926d40990da4cc237a36",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "tests_manual/test_p1_06x15a_decision_storage_identity_anatomy.py":
        "8f9e5cbe91670d1849dfb5f2593a48604c1302d46238eca511132838c0c3d93b",
}

WORK_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_06x15b"
)

CASES_ROOT = (
    WORK_ROOT
    / "cases"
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
        content_type: str = "text/html; charset=UTF-8",
    ) -> None:
        self.url = url
        self.text = text
        self.status_code = status_code
        self.headers = {
            "Content-Type": content_type,
        }

    @property
    def content(self) -> bytes:
        return self.text.encode("utf-8")

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            import requests

            error = requests.HTTPError(
                f"{self.status_code} for {self.url}"
            )
            error.response = self
            raise error


class FakeSession:
    def __init__(
        self,
        *,
        selected_eli: str,
        id_local: str | None,
    ) -> None:
        self.selected_eli = selected_eli
        self.id_local = id_local
        self.calls: list[str] = []
        self.closed = False

    def get(
        self,
        url: str,
        **kwargs,
    ) -> FakeResponse:
        self.calls.append(str(url))

        if "legal-content/EN/TXT/XML/" in str(url):
            return FakeResponse(
                url=str(url),
                text="<NOTICE/>",
                status_code=200,
                content_type="application/xml",
            )

        meta = (
            ""
            if self.id_local is None
            else (
                '<meta property="eli:id_local" '
                f'content="{self.id_local}" />'
            )
        )

        return FakeResponse(
            url=str(url),
            text=(
                "<html><head>"
                f"{meta}"
                "</head><body>"
                "synthetic ELI landing"
                "</body></html>"
            ),
            status_code=200,
        )

    def close(self) -> None:
        self.closed = True


def run_case(
    *,
    name: str,
    selected_eli: str,
    id_local: str | None,
    expected_folder: str,
) -> dict[str, Any]:
    case_root = CASES_ROOT / name

    if case_root.exists():
        shutil.rmtree(case_root)

    case_root.mkdir(
        parents=True,
        exist_ok=False,
    )

    session = FakeSession(
        selected_eli=selected_eli,
        id_local=id_local,
    )

    originals = {}

    patch_names = [
        "_parse_manifestations",
        "_download_manifestations",
        "_download_rdf_notices",
        "_fallback_direct_formats",
    ]

    for attr in patch_names:
        if hasattr(eli_scraper, attr):
            originals[attr] = getattr(
                eli_scraper,
                attr,
            )

    # Make the test about folder identity only.
    if hasattr(
        eli_scraper,
        "_parse_manifestations",
    ):
        eli_scraper._parse_manifestations = (
            lambda *args, **kwargs: {}
        )

    if hasattr(
        eli_scraper,
        "_download_manifestations",
    ):
        eli_scraper._download_manifestations = (
            lambda *args, **kwargs: {
                "pdf": 1,
                "html": 1,
                "xml": 1,
            }
        )

    if hasattr(
        eli_scraper,
        "_download_rdf_notices",
    ):
        eli_scraper._download_rdf_notices = (
            lambda *args, **kwargs: {
                "object_full.rdf": 1,
                "tree_full.rdf": 1,
            }
        )

    if hasattr(
        eli_scraper,
        "_fallback_direct_formats",
    ):
        eli_scraper._fallback_direct_formats = (
            lambda *args, **kwargs: None
        )

    result = None
    exception = None

    try:
        result = eli_scraper.scrape_eli_content(
            selected_eli,
            proxies=None,
            timeout=5,
            output_path=case_root,
            extract_zips=False,
            session=session,
        )

    except Exception as exc:
        exception = {
            "type":
                type(exc).__name__,
            "message":
                str(exc),
        }

    finally:
        for attr, value in originals.items():
            setattr(
                eli_scraper,
                attr,
                value,
            )

    returned_path = (
        Path(str(result))
        if result
        else None
    )

    actual_folder = (
        returned_path.name
        if returned_path
        else None
    )

    passed = (
        exception is None
        and actual_folder
        == expected_folder
    )

    return {
        "name":
            name,
        "selected_eli":
            selected_eli,
        "landing_id_local":
            id_local,
        "expected_folder":
            expected_folder,
        "actual_folder":
            actual_folder,
        "returned_path":
            str(returned_path)
            if returned_path
            else None,
        "session_calls":
            session.calls,
        "session_closed":
            session.closed,
        "exception":
            exception,
        "passed":
            passed,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X15B — CLEAN RED — "
        "ELI-AUTHORITATIVE STORAGE CELEX CONTRACT"
    )
    print("=" * 120)

    print()
    print("1. FROZEN HASH GATES")
    print("-" * 120)

    hashes_ok = True

    for relative, expected in (
        EXPECTED_HASHES.items()
    ):
        path = ROOT / relative
        actual = (
            digest(path)
            if path.is_file()
            else None
        )
        passed = actual == expected
        hashes_ok = hashes_ok and passed

        print(
            f"{relative}: "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print("  expected:", expected)
        print("  actual:  ", actual)

    if not hashes_ok:
        print(
            "P1-06X15B: ABORT — frozen baseline changed."
        )
        return 2

    print()
    print("2. CURRENT SOURCE CONTRACT")
    print("-" * 120)

    extractor_source = inspect.getsource(
        eli_scraper._extract_celex_from_eli_page
    )
    scrape_source = inspect.getsource(
        eli_scraper.scrape_eli_content
    )

    print(
        "_extract_celex_from_eli_page reads eli:id_local:",
        "eli:id_local"
        in extractor_source,
    )
    print(
        "scrape_eli_content uses page extractor:",
        "_extract_celex_from_eli_page("
        in scrape_source,
    )
    print(
        "scrape_eli_content currently has ELI-derived CELEX storage helper:",
        (
            "_celex_from_eli"
            in scrape_source
            or "_eli_base_legal_identity"
            in scrape_source
        ),
    )

    CASES_ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    print()
    print("3. OFFLINE STORAGE IDENTITY CASES")
    print("-" * 120)

    cases = [
        run_case(
            name="decision_conflicting_id_local",
            selected_eli=(
                "http://data.europa.eu/"
                "eli/dec/2014/77/oj"
            ),
            id_local="22014D0077",
            expected_folder="32014D0077",
        ),
        run_case(
            name="regulation_matching_id_local",
            selected_eli=(
                "http://data.europa.eu/"
                "eli/reg_impl/2016/99/oj"
            ),
            id_local="32016R0099",
            expected_folder="32016R0099",
        ),
        run_case(
            name="regulation_conflicting_id_local",
            selected_eli=(
                "http://data.europa.eu/"
                "eli/reg_impl/2016/99/oj"
            ),
            id_local="22016R0099",
            expected_folder="32016R0099",
        ),
    ]

    for row in cases:
        print()
        print(row["name"])
        print(
            " selected ELI:",
            row["selected_eli"],
        )
        print(
            " landing id_local:",
            row["landing_id_local"],
        )
        print(
            " expected folder:",
            row["expected_folder"],
        )
        print(
            " actual folder:",
            row["actual_folder"],
        )
        print(
            " exception:",
            row["exception"],
        )
        print(
            " RESULT:",
            "PASS"
            if row["passed"]
            else "RED",
        )

    nominal_green = next(
        row["passed"]
        for row in cases
        if row["name"]
        == "regulation_matching_id_local"
    )

    conflicting_cases = [
        row
        for row in cases
        if "conflicting_id_local"
        in row["name"]
    ]

    conflicting_green = all(
        row["passed"]
        for row in conflicting_cases
    )

    print()
    print("4. RESULT")
    print("-" * 120)
    print(
        "Matching metadata remains correct:",
        nominal_green,
    )
    print(
        "Conflicting id_local cannot override selected ELI legal identity:",
        conflicting_green,
    )
    print(
        "Production code modified by test:",
        False,
    )
    print(
        "External network used:",
        False,
    )

    if not nominal_green:
        print(
            "P1-06X15B: RED WITH NOMINAL/HARNESS REGRESSION — "
            "do not patch."
        )
        return 1

    if not conflicting_green:
        print(
            "P1-06X15B: EXPECTED CLEAN RED — "
            "scrape_eli_content currently lets landing-page eli:id_local "
            "override the legal identity encoded by the selected ELI URL."
        )
        return 1

    print(
        "P1-06X15B: GREEN — storage identity contract already enforced."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
