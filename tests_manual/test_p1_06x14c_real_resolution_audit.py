from __future__ import annotations

"""
P1-06X14C — REAL EUR-LEX RESOLUTION AUDIT OF THE 7 HISTORICAL X12 IDENTITY FAILURES

Purpose
-------
After P1-06X14 POST-PATCH GREEN V2, re-run ONLY the resolver against the
seven historical X12 requested->wrong-selected-ELI cases.

This is a real-network diagnostic, but it performs NO acquisition/download
and writes NO production corpus files.

For each requested CELEX it classifies:
- CORRECT_RESOLVED
- WRONG_RESOLVED              <-- product failure; must never happen
- CONFIRMED_NOT_FOUND
- INDETERMINATE
- TRANSIENT_FAILURE
- OTHER_ERROR

Two separate conclusions are reported:
1) IDENTITY_SAFETY_GREEN:
   zero WRONG_RESOLVED results.
2) CORPUS_REPAIR_READY:
   all seven requests resolve to their own legal identity.
   Only then should a targeted reacquisition campaign be launched.

The historical wrong target is printed for comparison only; it is NOT treated
as the expected current outcome.
"""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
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
    "tests_manual/test_p1_06x14_post_patch_identity_integrity_green_v2.py":
        "5e88f647d5f944c6ab422c7fd5aabfc66ad699299ec18c43fe439850c644b467",
}

GREEN_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "p1_06x14_post_patch_green_v2.json"
)

OUTPUT_JSON = (
    ROOT
    / "tests_manual"
    / "p1_06x14c_real_resolution_audit.json"
)

HISTORICAL_WRONG_TARGETS = {
    "32016R0098": "32025R0791",
    "32016R0099": "32025R0790",
    "32021R0931": "32025R0855",
    "32022R1210": "32026R1291",
    "32022R1994": "32024R3117",
    "32022R2060": "32025R0878",
    "32024R0855": "32024R3117",
}

CELEX_RE = re.compile(
    r"^3(?P<year>\d{4})(?P<kind>[RLD])(?P<number>\d{4})$",
    re.IGNORECASE,
)

ELI_RE = re.compile(
    r"/eli/"
    r"(?P<kind>"
    r"reg(?:_impl|_del)?"
    r"|dir(?:_impl|_del)?"
    r"|dec(?:_impl|_del)?"
    r")/"
    r"(?P<year>\d{4})/"
    r"(?P<number>\d+)"
    r"(?:/|$)",
    re.IGNORECASE,
)

KIND_TO_TYPE = {
    "R": "Regulation",
    "L": "Directive",
    "D": "Decision",
}

ELI_KIND_TO_CELEX_KIND = {
    "reg": "R",
    "reg_impl": "R",
    "reg_del": "R",
    "dir": "L",
    "dir_impl": "L",
    "dir_del": "L",
    "dec": "D",
    "dec_impl": "D",
    "dec_del": "D",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def parse_celex(celex: str) -> tuple[str, int, int]:
    match = CELEX_RE.match(celex)
    if not match:
        raise ValueError(f"Unsupported CELEX shape: {celex}")

    return (
        KIND_TO_TYPE[match.group("kind").upper()],
        int(match.group("year")),
        int(match.group("number")),
    )


def eli_base_celex(eli_url: str | None) -> str | None:
    if not eli_url:
        return None

    match = ELI_RE.search(str(eli_url))
    if not match:
        return None

    kind = ELI_KIND_TO_CELEX_KIND.get(
        match.group("kind").lower()
    )
    if kind is None:
        return None

    return (
        "3"
        + match.group("year")
        + kind
        + f"{int(match.group('number')):04d}"
    )


def green_evidence_ok() -> tuple[bool, dict[str, Any]]:
    if not GREEN_EVIDENCE.is_file():
        return False, {
            "reason": "missing",
            "path": str(GREEN_EVIDENCE),
        }

    payload = json.loads(
        GREEN_EVIDENCE.read_text(encoding="utf-8")
    )

    checks = payload.get("checks") or {}
    ok = (
        payload.get("phase") == "P1-06X14-POSTPATCH-V2"
        and payload.get("status") == "GREEN"
        and bool(checks)
        and all(value is True for value in checks.values())
        and (payload.get("failures") or []) == []
        and payload.get("production_code_modified_by_test") is False
        and payload.get("external_network_used") is False
    )

    return ok, {
        "phase": payload.get("phase"),
        "status": payload.get("status"),
        "checks": checks,
        "failures": payload.get("failures"),
        "production_code_modified_by_test":
            payload.get("production_code_modified_by_test"),
        "external_network_used":
            payload.get("external_network_used"),
    }


def classify_exception(exc: BaseException) -> tuple[str, dict[str, Any]]:
    status = getattr(exc, "status", None)
    status_value = getattr(status, "value", None)

    if status_value == "indeterminate":
        classification = "INDETERMINATE"
    elif status_value == "transient_failure":
        classification = "TRANSIENT_FAILURE"
    elif status_value == "confirmed_not_found":
        classification = "CONFIRMED_NOT_FOUND"
    else:
        classification = "OTHER_ERROR"

    cause = getattr(exc, "cause", None)

    return classification, {
        "type": type(exc).__name__,
        "message": str(exc),
        "resolution_status": status_value,
        "cause_type": (
            type(cause).__name__
            if cause is not None
            else None
        ),
        "cause_message": (
            str(cause)
            if cause is not None
            else None
        ),
    }


def resolve_one(
    requested_celex: str,
    historical_wrong_target: str,
    reference_date: str | None,
) -> dict[str, Any]:
    doc_type, year, number = parse_celex(
        requested_celex
    )

    try:
        result = eli_scraper.find_eli(
            doc_type,
            year,
            number,
            reference_date=reference_date,
        )
    except Exception as exc:
        classification, exception = classify_exception(
            exc
        )

        return {
            "requested_celex":
                requested_celex,
            "doc_type":
                doc_type,
            "year":
                year,
            "number":
                number,
            "historical_wrong_target":
                historical_wrong_target,
            "selected_eli":
                None,
            "selected_base_celex":
                None,
            "classification":
                classification,
            "identity_match":
                False,
            "exception":
                exception,
        }

    selected_base = eli_base_celex(
        result
    )

    if result is None:
        classification = "CONFIRMED_NOT_FOUND"
        identity_match = False
    elif selected_base == requested_celex:
        classification = "CORRECT_RESOLVED"
        identity_match = True
    else:
        classification = "WRONG_RESOLVED"
        identity_match = False

    return {
        "requested_celex":
            requested_celex,
        "doc_type":
            doc_type,
        "year":
            year,
        "number":
            number,
        "historical_wrong_target":
            historical_wrong_target,
        "selected_eli":
            result,
        "selected_base_celex":
            selected_base,
        "classification":
            classification,
        "identity_match":
            identity_match,
        "exception":
            None,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X14C — REAL EUR-LEX RESOLUTION AUDIT "
        "OF 7 HISTORICAL X12 IDENTITY FAILURES"
    )
    print("=" * 120)

    print()
    print("1. FROZEN PRODUCTION / GREEN EVIDENCE GATES")
    print("-" * 120)

    hashes_ok = True

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = digest(path) if path.is_file() else None
        passed = actual == expected
        hashes_ok = hashes_ok and passed

        print(f"{relative}: {'PASS' if passed else 'FAIL'}")
        print("  expected:", expected)
        print("  actual:  ", actual)

    evidence_ok, evidence_summary = green_evidence_ok()

    print(
        "X14 GREEN V2 evidence semantic gate:",
        "PASS" if evidence_ok else "FAIL",
    )
    print("  evidence:", evidence_summary)

    if not hashes_ok or not evidence_ok:
        print(
            "P1-06X14C: ABORT — frozen X14 GREEN baseline not established."
        )
        return 2

    reference_date = (
        getattr(config, "REFERENCE_DATE", None)
        or None
    )

    print()
    print("2. RESOLUTION PARAMETERS")
    print("-" * 120)
    print("reference_date:", reference_date)
    print(
        "config.ELI_BASE_URL:",
        getattr(config, "ELI_BASE_URL", None),
    )
    print(
        "config.ELI_MAX_RECURSION:",
        getattr(config, "ELI_MAX_RECURSION", None),
    )
    print(
        "documents:",
        len(HISTORICAL_WRONG_TARGETS),
    )
    print("external network used: True")
    print("acquisition/download invoked: False")

    print()
    print("3. REAL RESOLUTION RESULTS")
    print("-" * 120)

    rows = []

    for requested, old_wrong in HISTORICAL_WRONG_TARGETS.items():
        row = resolve_one(
            requested,
            old_wrong,
            reference_date,
        )
        rows.append(row)

        print()
        print(requested)
        print("  historical wrong target:", old_wrong)
        print("  selected ELI:", row["selected_eli"])
        print("  selected base CELEX:", row["selected_base_celex"])
        print("  classification:", row["classification"])
        print("  identity match:", row["identity_match"])
        print("  exception:", row["exception"])

    counts: dict[str, int] = {}
    for row in rows:
        key = row["classification"]
        counts[key] = counts.get(key, 0) + 1

    wrong_resolved = [
        row
        for row in rows
        if row["classification"] == "WRONG_RESOLVED"
    ]

    correct_resolved = [
        row
        for row in rows
        if row["classification"] == "CORRECT_RESOLVED"
    ]

    identity_safety_green = (
        len(wrong_resolved) == 0
    )

    corpus_repair_ready = (
        len(correct_resolved)
        == len(HISTORICAL_WRONG_TARGETS)
    )

    print()
    print("4. SUMMARY")
    print("-" * 120)
    print("classification counts:", dict(sorted(counts.items())))
    print("WRONG_RESOLVED:", len(wrong_resolved))
    print("CORRECT_RESOLVED:", len(correct_resolved))
    print("IDENTITY_SAFETY_GREEN:", identity_safety_green)
    print("CORPUS_REPAIR_READY:", corpus_repair_ready)

    payload = {
        "phase":
            "P1-06X14C",
        "reference_date":
            reference_date,
        "historical_wrong_targets":
            HISTORICAL_WRONG_TARGETS,
        "rows":
            rows,
        "classification_counts":
            dict(sorted(counts.items())),
        "identity_safety_green":
            identity_safety_green,
        "corpus_repair_ready":
            corpus_repair_ready,
        "wrong_resolved":
            wrong_resolved,
        "correct_resolved_count":
            len(correct_resolved),
        "production_code_modified_by_test":
            False,
        "production_corpus_modified_by_test":
            False,
        "external_network_used":
            True,
        "acquisition_download_invoked":
            False,
    }

    OUTPUT_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print("Evidence:", OUTPUT_JSON.relative_to(ROOT))
    print("Production code modified:", False)
    print("Production corpus modified:", False)

    print()
    print("5. RESULT")
    print("-" * 120)

    if not identity_safety_green:
        print(
            "P1-06X14C: PRODUCT RED — corrected resolver still returned "
            "at least one wrong legal identity."
        )
        return 1

    if corpus_repair_ready:
        print(
            "P1-06X14C: GREEN / REPAIR-READY — all seven historical "
            "wrong-identity requests now resolve to their own legal identity."
        )
        return 0

    print(
        "P1-06X14C: IDENTITY SAFETY GREEN, REPAIR NOT YET READY — "
        "no wrong legal act was returned, but one or more requests are "
        "not currently CORRECT_RESOLVED. Do not reacquire blindly."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
