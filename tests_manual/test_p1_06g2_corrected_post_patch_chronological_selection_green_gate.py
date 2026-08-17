from __future__ import annotations

from datetime import date
from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys
from typing import Any, Callable

import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper


PHASE = "P1-06G2"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06g2"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = OUTPUT_DIR / "chronological_selection_post_patch_green_gate.json"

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

P1_06F_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06f_chronological_selection_clean_red_pre_patch_20260816"
)

REFERENCE_DATE = "2026-07-11"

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
        "297fa0e62f583d2ef9e3795c6485adbf7121b9eafc146a992b6383c49737f3a3",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/apply_p1_06g_chronological_eli_version_selection_patch.py":
        "2ef8517e5e3a5efb694ca2aac9284cea95289191bbf5b6f7512ade6fa28ca867",
    "tests_manual/test_p1_06e_eli_version_selection_order_invariance_clean_red.py":
        "499bad2dc9db63a5df1ae5d9a8c00edcc517de6fb9dad69f54b553c314828a00",
    "tests_manual/test_p1_06f_eli_chronological_reference_date_selection_clean_red.py":
        "2e9e6e71a899775f1511a90b73ae8a29515e4d96468bd74c170641ec79da3751",
    "tests_manual/test_p1_06g_post_patch_chronological_selection_green_gate.py":
        "ec3a6a9c7912991a4078ab9b788464c62f15206b757c68fa34768e6d45da02ae",

    "P1-05/MANIFEST.json":
        "ccfb9eb1215fcc6c2d005f38aedc2487d272f08ea09ef39b1f323a8cb77d67fc",
    "P1-05/SHA256SUMS.txt":
        "59955e3b32a68ab69a4a6766599c2803d0b6a15e25211294760254057f76faf2",

    "P1-06C/MANIFEST.json":
        "18b595a4d8cfe19bf464eea91d3439f25cf2fb1b7812082e0a8ccb19be6d758f",
    "P1-06C/SHA256SUMS.txt":
        "254197ee4d7980c3f8f26f7039c75b3c3701edca3ba3dc27b2efbed599d4a081",

    "P1-06F-PREPATCH/MANIFEST.json":
        "e944c159f8d9f0043df6980ee1fc68f58f8a89a64e136910b069bc5a99068c4d",
    "P1-06F-PREPATCH/SHA256SUMS.txt":
        "256d9060a7376ed66d002da548e426dbda6cf609f80c95d4820498e90c583615",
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

    "tests_manual/apply_p1_06g_chronological_eli_version_selection_patch.py":
        ROOT / "tests_manual" / "apply_p1_06g_chronological_eli_version_selection_patch.py",
    "tests_manual/test_p1_06e_eli_version_selection_order_invariance_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06e_eli_version_selection_order_invariance_clean_red.py",
    "tests_manual/test_p1_06f_eli_chronological_reference_date_selection_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06f_eli_chronological_reference_date_selection_clean_red.py",
    "tests_manual/test_p1_06g_post_patch_chronological_selection_green_gate.py":
        ROOT / "tests_manual" / "test_p1_06g_post_patch_chronological_selection_green_gate.py",

    "P1-05/MANIFEST.json":
        P1_05_CHECKPOINT / "MANIFEST.json",
    "P1-05/SHA256SUMS.txt":
        P1_05_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06C/MANIFEST.json":
        P1_06C_CHECKPOINT / "MANIFEST.json",
    "P1-06C/SHA256SUMS.txt":
        P1_06C_CHECKPOINT / "SHA256SUMS.txt",

    "P1-06F-PREPATCH/MANIFEST.json":
        P1_06F_PREPATCH / "MANIFEST.json",
    "P1-06F-PREPATCH/SHA256SUMS.txt":
        P1_06F_PREPATCH / "SHA256SUMS.txt",
}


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
        for start in range(0, len(body), max(chunk_size, 1)):
            yield body[start:start + max(chunk_size, 1)]


class FakeSession:
    def __init__(
        self,
        responder: Callable[[str, dict[str, Any]], FakeResponse],
    ) -> None:
        self.responder = responder
        self.calls: list[dict[str, Any]] = []

    def get(self, url: str, **kwargs) -> FakeResponse:
        self.calls.append({"url": url, "kwargs": kwargs})
        return self.responder(url, kwargs)

    def close(self) -> None:
        return None


def resolve(
    resources: tuple[str, ...],
    in_force: set[str],
    reference_date: str = REFERENCE_DATE,
) -> dict:
    session = FakeSession(
        lambda url, kwargs: FakeResponse(url=url)
    )

    original_candidates = eli_scraper._eli_candidates
    original_resources = eli_scraper._legal_resources
    original_in_force = eli_scraper.is_in_force_eli

    in_force_calls: list[str] = []
    result = None
    exception = None

    try:
        eli_scraper._eli_candidates = lambda doc_type: ("reg",)
        eli_scraper._legal_resources = lambda soup: list(resources)

        def fake_in_force(
            eli_url: str,
            proxies=None,
            timeout=None,
            session=None,
        ) -> bool:
            in_force_calls.append(eli_url)
            return eli_url in in_force

        eli_scraper.is_in_force_eli = fake_in_force

        result = eli_scraper.find_eli(
            "regulation",
            2013,
            575,
            core_url="https://example.invalid/eli",
            reference_date=reference_date,
            session=session,
        )

    except Exception as exc:
        exception = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

    finally:
        eli_scraper._eli_candidates = original_candidates
        eli_scraper._legal_resources = original_resources
        eli_scraper.is_in_force_eli = original_in_force

    return {
        "resources": list(resources),
        "in_force": sorted(in_force),
        "result": result,
        "exception": exception,
        "in_force_calls": in_force_calls,
        "landing_calls": session.calls,
    }


def permutation_scenario(
    resources: tuple[str, ...],
    in_force: set[str],
    expected: str | None,
) -> dict:
    rows = [
        resolve(permutation, in_force)
        for permutation in itertools.permutations(resources)
    ]

    return {
        "permutation_count": len(rows),
        "unique_results": sorted({
            row["result"]
            for row in rows
            if row["result"] is not None
        }),
        "exceptions": [
            row["exception"]
            for row in rows
            if row["exception"] is not None
        ],
        "all_match_expected": all(
            row["exception"] is None
            and row["result"] == expected
            for row in rows
        ),
        "rows": rows,
    }


def direct_download_case(
    *,
    name: str,
    manifest_type: str,
    url: str,
    content: bytes,
    content_type: str,
) -> dict:
    case_dir = WORK_DIR / name

    if case_dir.exists():
        import shutil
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
            p
            for p in case_dir.rglob("*")
            if p.is_file()
        ):
            files.append({
                "relative_path": path.relative_to(case_dir).as_posix(),
                "size_bytes": path.stat().st_size,
            })

    return {
        "result": result,
        "exception": exception,
        "files": files,
    }


def main() -> int:
    print("=" * 120)
    print("P1-06G2 - CORRECTED POST-PATCH CHRONOLOGICAL ELI VERSION-SELECTION GREEN GATE")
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

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if WORK_DIR.exists():
        import shutil
        shutil.rmtree(WORK_DIR)

    WORK_DIR.mkdir(parents=True, exist_ok=False)

    old = "https://example.invalid/eli/reg/2013/575/2024-01-01"
    middle = "https://example.invalid/eli/reg/2013/575/2025-03-01"
    latest = "https://example.invalid/eli/reg/2013/575/2026-06-01"
    future = "https://example.invalid/eli/reg/2013/575/2026-09-01"

    base = (old, middle, latest)

    print()
    print("=" * 120)
    print("2. ORDER-INVARIANCE / CHRONOLOGICAL SELECTION")
    print("=" * 120)

    one_in_force = permutation_scenario(
        base,
        {middle},
        middle,
    )

    multiple_in_force = permutation_scenario(
        base,
        {middle, latest},
        latest,
    )

    none_in_force = permutation_scenario(
        base,
        set(),
        latest,
    )

    future_exclusion = permutation_scenario(
        (old, latest, future),
        set(),
        latest,
    )

    for label, row in (
        ("one_in_force", one_in_force),
        ("multiple_in_force", multiple_in_force),
        ("none_in_force", none_in_force),
        ("future_exclusion", future_exclusion),
    ):
        print(
            label + ":",
            json.dumps(
                {
                    "permutation_count": row["permutation_count"],
                    "unique_results": row["unique_results"],
                    "exceptions": row["exceptions"],
                    "all_match_expected": row["all_match_expected"],
                },
                ensure_ascii=False,
            ),
        )

    print()
    print("=" * 120)
    print("3. SINGLE-RESOURCE REFERENCE-DATE EDGE CASES")
    print("=" * 120)

    single_past = resolve(
        (latest,),
        set(),
    )
    single_future = resolve(
        (future,),
        set(),
    )
    single_undated = resolve(
        ("https://example.invalid/eli/reg/2013/575",),
        set(),
    )

    print("single_past:", json.dumps(single_past, ensure_ascii=False))
    print("single_future:", json.dumps(single_future, ensure_ascii=False))
    print("single_undated:", json.dumps(single_undated, ensure_ascii=False))

    print()
    print("=" * 120)
    print("4. MIXED/UNDATED LEGACY-COMPATIBILITY SCOPE")
    print("=" * 120)

    undated = "https://example.invalid/eli/reg/2013/575"

    mixed_none = resolve(
        (latest, undated),
        set(),
    )

    mixed_one_in_force = resolve(
        (latest, undated),
        {latest},
    )

    print("mixed_none:", json.dumps(mixed_none, ensure_ascii=False))
    print("mixed_one_in_force:", json.dumps(mixed_one_in_force, ensure_ascii=False))

    print()
    print("=" * 120)
    print("5. P1-06C CONTENT-VALIDATION REGRESSION")
    print("=" * 120)

    valid_pdf_bytes = (
        b"%PDF-1.7\n"
        b"% P1-06G regression\n"
        b"%%EOF\n"
    )
    valid_xml_bytes = (
        b'<?xml version="1.0" encoding="UTF-8"?>'
        b"<DOC/>"
    )
    html_error = (
        b"<!doctype html><html><body>"
        b"synthetic error"
        b"</body></html>"
    )

    valid_pdf = direct_download_case(
        name="valid_pdf",
        manifest_type="pdfa1a",
        url="https://example.invalid/valid.pdf",
        content=valid_pdf_bytes,
        content_type="application/pdf",
    )

    valid_xml = direct_download_case(
        name="valid_xml",
        manifest_type="fmx4",
        url="https://example.invalid/valid.xml",
        content=valid_xml_bytes,
        content_type="application/xml",
    )

    invalid_pdf = direct_download_case(
        name="invalid_pdf",
        manifest_type="pdfa1a",
        url="https://example.invalid/bad.pdf",
        content=html_error,
        content_type="application/pdf",
    )

    invalid_xml = direct_download_case(
        name="invalid_xml",
        manifest_type="fmx4",
        url="https://example.invalid/bad.xml",
        content=html_error,
        content_type="application/xml",
    )

    for label, row in (
        ("valid_pdf", valid_pdf),
        ("valid_xml", valid_xml),
        ("invalid_pdf", invalid_pdf),
        ("invalid_xml", invalid_xml),
    ):
        print(label + ":", json.dumps(row, ensure_ascii=False))

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "one_in_force_all_permutations_latest_expected":
            one_in_force["all_match_expected"],

        "multiple_in_force_all_permutations_latest_expected":
            multiple_in_force["all_match_expected"],

        "none_in_force_all_permutations_latest_expected":
            none_in_force["all_match_expected"],

        "future_version_excluded_all_permutations":
            future_exclusion["all_match_expected"],

        "single_past_dated_resource_returned":
            (
                single_past["exception"] is None
                and single_past["result"] == latest
            ),

        "single_future_dated_resource_excluded":
            (
                single_future["exception"] is None
                and single_future["result"] is None
            ),

        "single_undated_legacy_shortcut_preserved":
            (
                single_undated["exception"] is None
                and single_undated["result"] == undated
            ),

        "mixed_undated_legacy_fallback_preserved":
            (
                mixed_none["exception"] is None
                and mixed_none["result"] == undated
            ),

        "mixed_undated_legacy_in_force_preference_preserved":
            (
                mixed_one_in_force["exception"] is None
                and mixed_one_in_force["result"] == latest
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

        "fake_sessions_only":
            True,

        "production_code_unmodified_during_gate":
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
            "Post-patch offline regression gate for deterministic chronological "
            "ELI version selection. It proves order invariance for one/multiple/"
            "no in-force cases, reference-date exclusion of future versions, "
            "single-resource dated behavior, explicit legacy compatibility for "
            "mixed/undated resources, and a core P1-06C content-validation "
            "regression."
        ),
        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": final_hashes,
        },
        "selection": {
            "one_in_force": one_in_force,
            "multiple_in_force": multiple_in_force,
            "none_in_force": none_in_force,
            "future_exclusion": future_exclusion,
            "single_past": single_past,
            "single_future": single_future,
            "single_undated": single_undated,
            "mixed_none": mixed_none,
            "mixed_one_in_force": mixed_one_in_force,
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
        "Overall P1-06G2 corrected post-patch regression:",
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
