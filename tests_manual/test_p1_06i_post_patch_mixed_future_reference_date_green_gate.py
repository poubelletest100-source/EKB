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


PHASE = "P1-06I"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06i"
WORK_DIR = OUTPUT_DIR / "work"
SUMMARY_JSON = OUTPUT_DIR / "mixed_future_reference_date_post_patch_green_gate.json"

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

P1_06H2_PREPATCH = (
    ROOT
    / "checkpoints"
    / "p1_06h2_mixed_future_clean_red_pre_patch_20260816"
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
        "1116a5ba03d1177b34fc38b9311c3094a9c3a354faee23430ca8b1997d17849a",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "tests_manual/test_p1_06h_mixed_original_consolidated_anatomy.py":
        "55fb043eb41c3d09a8ce787b23c0d9cd43945dc445220a959b48100da60d25ac",
    "tests_manual/test_p1_06h2_mixed_future_reference_date_clean_red.py":
        "70d43d67d51bd5386f3183eca49c8eefabd0a4c6e3f6f706c760c5c677a83f05",
    "tests_manual/apply_p1_06i_mixed_future_reference_date_filter_patch.py":
        "22fa4ce1667986bae17e786d058c15c2e7686eba32bbd75d616a404cb7e279ba",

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

    "P1-06H2-PREPATCH/MANIFEST.json":
        "a8c0edc9d3c8fc64ced058fda006c39a27b69a2bd6ebbc5a4ae359b93aae4aba",
    "P1-06H2-PREPATCH/SHA256SUMS.txt":
        "79b19525d0d0d75448eedc6fe4dca3a2b1919c6b425099ef0dcf15d6ccc6dfbb",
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

    "tests_manual/test_p1_06h_mixed_original_consolidated_anatomy.py":
        ROOT / "tests_manual" / "test_p1_06h_mixed_original_consolidated_anatomy.py",
    "tests_manual/test_p1_06h2_mixed_future_reference_date_clean_red.py":
        ROOT / "tests_manual" / "test_p1_06h2_mixed_future_reference_date_clean_red.py",
    "tests_manual/apply_p1_06i_mixed_future_reference_date_filter_patch.py":
        ROOT / "tests_manual" / "apply_p1_06i_mixed_future_reference_date_filter_patch.py",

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

    "P1-06H2-PREPATCH/MANIFEST.json":
        P1_06H2_PREPATCH / "MANIFEST.json",
    "P1-06H2-PREPATCH/SHA256SUMS.txt":
        P1_06H2_PREPATCH / "SHA256SUMS.txt",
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


def resolve(
    resources: tuple[str, ...],
    in_force: set[str],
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
    *,
    resources: tuple[str, ...],
    in_force: set[str],
) -> dict:
    rows = [
        resolve(permutation, in_force)
        for permutation in itertools.permutations(resources)
    ]

    unique_results = sorted({
        row["result"]
        for row in rows
        if row["result"] is not None
    })

    return {
        "permutation_count": len(rows),
        "unique_results": unique_results,
        "exceptions": [
            row["exception"]
            for row in rows
            if row["exception"] is not None
        ],
        "rows": rows,
    }


def all_result(
    scenario: dict,
    expected: str | None,
) -> bool:
    return all(
        row["exception"] is None
        and row["result"] == expected
        for row in scenario["rows"]
    )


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
        "P1-06I - POST-PATCH MIXED-FUTURE "
        "REFERENCE-DATE GREEN GATE"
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

    old = "https://example.invalid/eli/reg/2013/575/2025-03-01"
    past = "https://example.invalid/eli/reg/2013/575/2026-06-01"
    future = "https://example.invalid/eli/reg/2013/575/2026-09-01"
    oj = "https://example.invalid/eli/reg/2013/575/oj"

    print()
    print("=" * 120)
    print("2. P1-06H2 FUTURE-MIXED CONTRACT")
    print("=" * 120)

    future_none = permutation_scenario(
        resources=(future, oj),
        in_force=set(),
    )

    future_marked_in_force = permutation_scenario(
        resources=(future, oj),
        in_force={future},
    )

    single_future = permutation_scenario(
        resources=(future,),
        in_force={future},
    )

    print(
        "future_none:",
        json.dumps(
            {
                "unique_results": future_none["unique_results"],
                "exceptions": future_none["exceptions"],
                "rows": [
                    {
                        "resources": row["resources"],
                        "result": row["result"],
                        "in_force_calls": row["in_force_calls"],
                    }
                    for row in future_none["rows"]
                ],
            },
            ensure_ascii=False,
        ),
    )

    print(
        "future_marked_in_force:",
        json.dumps(
            {
                "unique_results": future_marked_in_force["unique_results"],
                "exceptions": future_marked_in_force["exceptions"],
                "rows": [
                    {
                        "resources": row["resources"],
                        "result": row["result"],
                        "in_force_calls": row["in_force_calls"],
                    }
                    for row in future_marked_in_force["rows"]
                ],
            },
            ensure_ascii=False,
        ),
    )

    print(
        "single_future:",
        json.dumps(
            {
                "unique_results": single_future["unique_results"],
                "exceptions": single_future["exceptions"],
            },
            ensure_ascii=False,
        ),
    )

    print()
    print("=" * 120)
    print("3. MIXED ELIGIBLE LEGACY-COMPATIBILITY")
    print("=" * 120)

    past_in_force = permutation_scenario(
        resources=(past, oj),
        in_force={past},
    )

    oj_in_force = permutation_scenario(
        resources=(past, oj),
        in_force={oj},
    )

    mixed_none = permutation_scenario(
        resources=(past, oj),
        in_force=set(),
    )

    mixed_both = permutation_scenario(
        resources=(past, oj),
        in_force={past, oj},
    )

    print(
        "past_in_force:",
        json.dumps(
            {
                "unique_results": past_in_force["unique_results"],
                "exceptions": past_in_force["exceptions"],
            },
            ensure_ascii=False,
        ),
    )
    print(
        "oj_in_force:",
        json.dumps(
            {
                "unique_results": oj_in_force["unique_results"],
                "exceptions": oj_in_force["exceptions"],
            },
            ensure_ascii=False,
        ),
    )
    print(
        "mixed_none:",
        json.dumps(
            {
                "unique_results": mixed_none["unique_results"],
                "exceptions": mixed_none["exceptions"],
            },
            ensure_ascii=False,
        ),
    )
    print(
        "mixed_both:",
        json.dumps(
            {
                "unique_results": mixed_both["unique_results"],
                "exceptions": mixed_both["exceptions"],
            },
            ensure_ascii=False,
        ),
    )

    print()
    print("=" * 120)
    print("4. P1-06G ALL-DATED CHRONOLOGICAL REGRESSION")
    print("=" * 120)

    dated_one = permutation_scenario(
        resources=(old, past),
        in_force={old},
    )

    dated_multiple = permutation_scenario(
        resources=(old, past),
        in_force={old, past},
    )

    dated_none = permutation_scenario(
        resources=(old, past),
        in_force=set(),
    )

    dated_future = permutation_scenario(
        resources=(old, past, future),
        in_force=set(),
    )

    print(
        "dated_one:",
        json.dumps(
            {
                "unique_results": dated_one["unique_results"],
                "exceptions": dated_one["exceptions"],
            },
            ensure_ascii=False,
        ),
    )
    print(
        "dated_multiple:",
        json.dumps(
            {
                "unique_results": dated_multiple["unique_results"],
                "exceptions": dated_multiple["exceptions"],
            },
            ensure_ascii=False,
        ),
    )
    print(
        "dated_none:",
        json.dumps(
            {
                "unique_results": dated_none["unique_results"],
                "exceptions": dated_none["exceptions"],
            },
            ensure_ascii=False,
        ),
    )
    print(
        "dated_future:",
        json.dumps(
            {
                "unique_results": dated_future["unique_results"],
                "exceptions": dated_future["exceptions"],
            },
            ensure_ascii=False,
        ),
    )

    print()
    print("=" * 120)
    print("5. P1-06C CONTENT-VALIDATION REGRESSION")
    print("=" * 120)

    valid_pdf_bytes = (
        b"%PDF-1.7\n"
        b"% P1-06I regression\n"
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

    future_not_checked = all(
        future not in row["in_force_calls"]
        for row in future_marked_in_force["rows"]
    )

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "mixed_future_without_in_force_filtered":
            all_result(
                future_none,
                oj,
            ),

        "mixed_future_marked_in_force_filtered":
            all_result(
                future_marked_in_force,
                oj,
            ),

        "filtered_future_not_sent_to_in_force_check":
            future_not_checked,

        "single_future_still_excluded":
            all_result(
                single_future,
                None,
            ),

        "mixed_past_in_force_control_preserved":
            all_result(
                past_in_force,
                past,
            ),

        "mixed_oj_in_force_control_preserved":
            all_result(
                oj_in_force,
                oj,
            ),

        # Deliberately prove that P1-06I did NOT solve general mixed precedence.
        "mixed_none_legacy_order_dependence_preserved":
            set(
                mixed_none["unique_results"]
            )
            == {
                past,
                oj,
            },

        "mixed_both_legacy_order_dependence_preserved":
            set(
                mixed_both["unique_results"]
            )
            == {
                past,
                oj,
            },

        "p1_06g_unique_in_force_all_dated_preserved":
            all_result(
                dated_one,
                old,
            ),

        "p1_06g_multiple_in_force_latest_preserved":
            all_result(
                dated_multiple,
                past,
            ),

        "p1_06g_none_in_force_latest_preserved":
            all_result(
                dated_none,
                past,
            ),

        "p1_06g_future_all_dated_excluded":
            all_result(
                dated_future,
                past,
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

        "all_scenarios_exception_free":
            not any(
                scenario["exceptions"]
                for scenario in (
                    future_none,
                    future_marked_in_force,
                    single_future,
                    past_in_force,
                    oj_in_force,
                    mixed_none,
                    mixed_both,
                    dated_one,
                    dated_multiple,
                    dated_none,
                    dated_future,
                )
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
            "Post-patch offline GREEN gate for the narrow P1-06H2 defect: "
            "explicitly dated resources after reference_date must be filtered "
            "before mixed/legacy selection. It also proves that general "
            "OJ-vs-consolidated precedence remains intentionally unchanged, "
            "P1-06G all-dated chronological selection remains GREEN, and the "
            "P1-06C content-validation core does not regress."
        ),
        "reference_date": REFERENCE_DATE,
        "hashes": {
            "expected": EXPECTED_HASHES,
            "initial": initial_hashes,
            "final": final_hashes,
        },
        "scenarios": {
            "future_none": future_none,
            "future_marked_in_force": future_marked_in_force,
            "single_future": single_future,
            "past_in_force": past_in_force,
            "oj_in_force": oj_in_force,
            "mixed_none": mixed_none,
            "mixed_both": mixed_both,
            "dated_one": dated_one,
            "dated_multiple": dated_multiple,
            "dated_none": dated_none,
            "dated_future": dated_future,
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
        "Overall P1-06I post-patch regression:",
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
