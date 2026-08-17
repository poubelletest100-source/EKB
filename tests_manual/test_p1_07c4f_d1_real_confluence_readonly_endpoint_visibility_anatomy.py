"""
P1-07C4F-D1 — REAL CONFLUENCE READ-ONLY ENDPOINT / VISIBILITY ANATOMY

This diagnostic is READ-ONLY. It allows GET only and raises immediately on any
other HTTP method.

It diagnoses the C4F preflight 404 by comparing:
- authenticated current user (REST v1)
- direct page lookup by expected ID (REST v1)
- direct page lookup by expected ID (REST v2)
- title lookup in the expected space (REST v1)
- title lookup in the expected space (REST v2)

No production code, checkpoint, page, or historical evidence is modified.
"""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d1"
)

RUNS_DIR = OUTPUT_DIR / "runs"

C4F_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_bounded_real_confluence_batch_certification.py"
)

C4F_RED_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "runs"
    / "20260817T005943.405974Z_bounded_real_confluence_batch_certification.json"
)

C4F_STATE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json"
)

PRODUCTION = ROOT / "modules" / "confluencer.py"

C4E_V4_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4e_v4"
    / "final_distinct_local_control_plane_certification.json"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "b055aaf523c34947aa4346800e70e215a4211ec15898babb4c60170496ed1ac7",
    "tests_manual/test_p1_07c4e_v4/final_distinct_local_control_plane_certification.json":
        "254617d089c0561759f70d0eb609bdecce0d00aac9449100b723d0bba1b6c2c8",
    "tests_manual/test_p1_07c4f_bounded_real_confluence_batch_certification.py":
        "ef0240766c8cc60444c5e85c821bed1fc077ea14123ec48c813f159a1c9f3c41",
    "tests_manual/test_p1_07c4f/runs/20260817T005943.405974Z_bounded_real_confluence_batch_certification.json":
        "6de4972da353a4ac7e6371e91e289db1359ea132251e7786e1c891cd9be9c463",
}

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"
TARGET_ROOT_TITLE = "ekb_space"
TARGET_ROOT_PAGE_ID = "65825"
PILOT_TITLE = "EKB_RPC_PILOT_AIFMD_069A"
PILOT_PAGE_ID = "2981890"


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def safe_json(response) -> Any:
    try:
        return response.json()
    except Exception:
        return None


def summarize_page(payload: Any) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None

    space = payload.get("space")
    ancestors = payload.get("ancestors")

    return {
        "id": payload.get("id"),
        "title": payload.get("title"),
        "status": payload.get("status"),
        "spaceId": (
            payload.get("spaceId")
            if payload.get("spaceId") is not None
            else (
                space.get("id")
                if isinstance(space, dict)
                else None
            )
        ),
        "spaceKey": (
            space.get("key")
            if isinstance(space, dict)
            else None
        ),
        "parentId": payload.get("parentId"),
        "ancestor_ids": [
            str(row.get("id"))
            for row in (ancestors or [])
            if isinstance(row, dict)
        ],
        "version": (
            payload.get("version") or {}
        ).get("number"),
    }


def summarize_user(payload: Any) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None

    return {
        "type": payload.get("type"),
        "accountId": payload.get("accountId"),
        "accountType": payload.get("accountType"),
        "displayName": payload.get("displayName"),
        "publicName": payload.get("publicName"),
        "isGuest": payload.get("isGuest"),
        "isExternalCollaborator":
            payload.get("isExternalCollaborator"),
    }


def clean_url(url: str) -> str:
    parsed = urlparse(str(url))
    if parsed.scheme and parsed.netloc:
        return (
            parsed.scheme
            + "://"
            + parsed.netloc
            + parsed.path
        )
    return str(url).split("?", 1)[0]


def request_get(session, url: str, params=None) -> dict[str, Any]:
    response = session.get(
        url,
        params=params,
        timeout=30,
    )
    payload = safe_json(response)

    row = {
        "status_code": response.status_code,
        "url": clean_url(response.url),
        "json": payload,
    }

    if payload is None:
        row["text_prefix"] = response.text[:500]

    return row


def extract_v1_results(row: dict[str, Any]) -> list[dict[str, Any]]:
    payload = row.get("json")
    if not isinstance(payload, dict):
        return []

    results = payload.get("results")
    if not isinstance(results, list):
        return []

    return [
        summarize_page(item)
        for item in results
        if isinstance(item, dict)
    ]


def extract_v2_results(row: dict[str, Any]) -> list[dict[str, Any]]:
    return extract_v1_results(row)


def find_exact(
    rows: list[dict[str, Any]],
    *,
    title: str,
) -> list[dict[str, Any]]:
    return [
        row
        for row in rows
        if row
        and str(row.get("title")) == title
    ]


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D1 — REAL CONFLUENCE READ-ONLY ENDPOINT / VISIBILITY ANATOMY"
    )
    print("=" * 120)

    run_id = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S.%fZ")

    evidence: dict[str, Any] = {
        "phase": "P1-07C4F-D1",
        "run_id": run_id,
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "requests": [],
        "error": None,
        "network_write_attempts": [],
    }

    import requests

    original_request = requests.sessions.Session.request
    network_rows = []
    write_attempts = []

    def audited_get_only(
        session,
        method,
        url,
        *args,
        **kwargs,
    ):
        method_upper = str(method).upper()

        row = {
            "method": method_upper,
            "url": clean_url(str(url)),
        }

        if method_upper != "GET":
            write_attempts.append(row)
            raise AssertionError(
                f"NON-GET HTTP METHOD BLOCKED: {method_upper} {clean_url(str(url))}"
            )

        try:
            response = original_request(
                session,
                method,
                url,
                *args,
                **kwargs,
            )
        except Exception as exc:
            row["error"] = (
                f"{type(exc).__name__}: {exc}"
            )
            network_rows.append(row)
            raise

        row["status_code"] = response.status_code
        network_rows.append(row)
        return response

    requests.sessions.Session.request = audited_get_only

    try:
        print()
        print("1. FROZEN C4F RED CHAIN")
        print("-" * 120)

        frozen = {}
        frozen_green = True

        for relative, expected in EXPECTED_HASHES.items():
            path = ROOT / relative
            actual = digest(path) if path.is_file() else None
            passed = actual == expected

            frozen[relative] = {
                "expected": expected,
                "actual": actual,
                "pass": passed,
            }

            frozen_green = frozen_green and passed

            print(
                relative,
                "PASS" if passed else "FAIL",
            )

        state_absent = not C4F_STATE.exists()

        print(
            "C4F state absent:",
            "PASS" if state_absent else "FAIL",
        )

        evidence["frozen"] = frozen
        evidence["checks"]["frozen_c4f_red_chain"] = frozen_green
        evidence["checks"]["c4f_state_absent"] = state_absent

        if not frozen_green or not state_absent:
            raise RuntimeError(
                "Frozen C4F RED chain/state precondition changed"
            )

        print()
        print("2. ENVIRONMENT")
        print("-" * 120)

        env = {
            "url": os.environ.get(
                "EKB_CONFLUENCE_URL", ""
            ).strip().rstrip("/"),
            "space_key": os.environ.get(
                "EKB_CONFLUENCE_SPACE_KEY", ""
            ).strip(),
            "user": os.environ.get(
                "EKB_CONFLUENCE_USER", ""
            ).strip(),
            "password": os.environ.get(
                "EKB_CONFLUENCE_PASSWORD", ""
            ),
        }

        env_checks = {
            "url_exact":
                env["url"] == TARGET_URL,
            "space_key_exact":
                env["space_key"] == TARGET_SPACE_KEY,
            "user_exact":
                env["user"] == TARGET_USER,
            "token_present":
                bool(env["password"]),
        }

        for name, passed in env_checks.items():
            print(
                name,
                "PASS" if passed else "FAIL",
            )

        evidence["environment"] = {
            "url": env["url"],
            "space_key": env["space_key"],
            "user": env["user"],
            "token_present": bool(env["password"]),
            "token_recorded": False,
        }
        evidence["checks"]["environment_exact"] = all(env_checks.values())

        if not all(env_checks.values()):
            raise RuntimeError(
                "Environment mismatch"
            )

        session = requests.Session()
        session.auth = (
            env["user"],
            env["password"],
        )
        session.headers.update(
            {"Accept": "application/json"}
        )

        print()
        print("3. AUTHENTICATED CURRENT USER — V1")
        print("-" * 120)

        current_user = request_get(
            session,
            env["url"]
            + "/rest/api/user/current",
        )

        current_user_summary = summarize_user(
            current_user.get("json")
        )

        print(
            "status:",
            current_user["status_code"],
        )
        print(
            "user:",
            current_user_summary,
        )

        evidence["current_user"] = {
            "status_code": current_user["status_code"],
            "summary": current_user_summary,
        }

        auth_green = (
            current_user["status_code"] == 200
            and isinstance(
                current_user_summary,
                dict,
            )
        )
        evidence["checks"]["authenticated_current_user_200"] = auth_green

        print()
        print("4. DIRECT PAGE LOOKUP — V1 vs V2")
        print("-" * 120)

        targets = {
            "root": {
                "id": TARGET_ROOT_PAGE_ID,
                "title": TARGET_ROOT_TITLE,
            },
            "pilot": {
                "id": PILOT_PAGE_ID,
                "title": PILOT_TITLE,
            },
        }

        direct = {}

        for name, target in targets.items():
            page_id = target["id"]

            v1 = request_get(
                session,
                env["url"]
                + "/rest/api/content/"
                + page_id,
                params={
                    "expand":
                        "space,ancestors,version,body.storage"
                },
            )

            v2 = request_get(
                session,
                env["url"]
                + "/api/v2/pages/"
                + page_id,
                params={
                    "body-format": "storage"
                },
            )

            direct[name] = {
                "v1_status": v1["status_code"],
                "v1_page": summarize_page(
                    v1.get("json")
                ),
                "v2_status": v2["status_code"],
                "v2_page": summarize_page(
                    v2.get("json")
                ),
            }

            print(
                name,
                "v1=",
                v1["status_code"],
                direct[name]["v1_page"],
            )
            print(
                name,
                "v2=",
                v2["status_code"],
                direct[name]["v2_page"],
            )

        evidence["direct_lookup"] = direct

        print()
        print("5. TITLE LOOKUP IN EXPECTED SPACE — V1 vs V2")
        print("-" * 120)

        title_lookup = {}

        for name, target in targets.items():
            title = target["title"]

            v1 = request_get(
                session,
                env["url"]
                + "/rest/api/content",
                params={
                    "spaceKey":
                        TARGET_SPACE_KEY,
                    "title":
                        title,
                    "expand":
                        "space,ancestors,version",
                    "limit":
                        50,
                },
            )

            v2 = request_get(
                session,
                env["url"]
                + "/api/v2/pages",
                params={
                    "space-id":
                        TARGET_SPACE_ID,
                    "title":
                        title,
                    "limit":
                        50,
                },
            )

            v1_rows = find_exact(
                extract_v1_results(v1),
                title=title,
            )
            v2_rows = find_exact(
                extract_v2_results(v2),
                title=title,
            )

            title_lookup[name] = {
                "expected_id": target["id"],
                "expected_title": title,
                "v1_status": v1["status_code"],
                "v1_exact_results": v1_rows,
                "v2_status": v2["status_code"],
                "v2_exact_results": v2_rows,
            }

            print(
                name,
                "V1 status/results:",
                v1["status_code"],
                v1_rows,
            )
            print(
                name,
                "V2 status/results:",
                v2["status_code"],
                v2_rows,
            )

        evidence["title_lookup"] = title_lookup

        print()
        print("6. CLASSIFICATION")
        print("-" * 120)

        v1_both_200 = all(
            direct[name]["v1_status"] == 200
            for name in targets
        )

        v2_both_200 = all(
            direct[name]["v2_status"] == 200
            for name in targets
        )

        v2_both_404 = all(
            direct[name]["v2_status"] == 404
            for name in targets
        )

        found_ids = {}

        for name in targets:
            ids = set()

            for source in (
                title_lookup[name]["v1_exact_results"],
                title_lookup[name]["v2_exact_results"],
            ):
                for row in source:
                    if row and row.get("id") is not None:
                        ids.add(str(row["id"]))

            found_ids[name] = sorted(ids)

        expected_ids_found = all(
            targets[name]["id"]
            in found_ids[name]
            for name in targets
        )

        different_ids_found = any(
            found_ids[name]
            and targets[name]["id"]
            not in found_ids[name]
            for name in targets
        )

        if not auth_green:
            classification = (
                "AUTHENTICATION_OR_CONFLUENCE_SITE_ACCESS_RED"
            )
            product_implication = (
                "Do not patch C4F or production. Fix/verify token and site access first."
            )

        elif v1_both_200 and v2_both_404:
            classification = (
                "C4F_HARNESS_REST_V2_READBACK_COMPATIBILITY_RED"
            )
            product_implication = (
                "Expected pages are visible through Confluence REST v1 while v2 "
                "direct lookup returns 404. Patch only the C4F read-only/read-back "
                "harness to use the proven v1 content endpoint."
            )

        elif v1_both_200 and v2_both_200:
            classification = (
                "TRANSIENT_OR_REQUEST_SHAPE_RED_NOT_REPRODUCED"
            )
            product_implication = (
                "Both APIs now see the expected IDs. Preserve this diagnostic and "
                "inspect the original C4F request/evidence before retrying."
            )

        elif different_ids_found:
            classification = (
                "REAL_CONFLUENCE_TARGET_PAGE_ID_DRIFT"
            )
            product_implication = (
                "Titles are visible but at different page IDs. Reconcile target IDs "
                "before any real write."
            )

        elif expected_ids_found:
            classification = (
                "DIRECT_LOOKUP_VISIBILITY_OR_STATUS_ANOMALY"
            )
            product_implication = (
                "Expected IDs are discoverable by title but direct lookup differs. "
                "Do not write until the API behavior is reconciled."
            )

        else:
            classification = (
                "REAL_CONFLUENCE_CONTENT_VISIBILITY_OR_TARGET_DRIFT_RED"
            )
            product_implication = (
                "Authentication succeeds but expected pages cannot be reliably "
                "resolved. Reconcile permissions/content state before any write."
            )

        evidence["classification"] = classification
        evidence["status"] = "DIAGNOSTIC_COMPLETE"
        evidence["derived"] = {
            "v1_both_expected_ids_200": v1_both_200,
            "v2_both_expected_ids_200": v2_both_200,
            "v2_both_expected_ids_404": v2_both_404,
            "found_ids_by_title": found_ids,
            "expected_ids_found_by_title": expected_ids_found,
            "different_ids_found_by_title": different_ids_found,
            "product_implication": product_implication,
        }

        print("classification:", classification)
        print("implication:", product_implication)

    except Exception as exc:
        evidence["status"] = "HARNESS_RED"
        evidence["classification"] = (
            "C4F_D1_HARNESS_OR_PRECONDITION_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D1 HARNESS RED:",
            evidence["error"],
        )

    finally:
        requests.sessions.Session.request = (
            original_request
        )

        evidence["requests"] = network_rows
        evidence["network_write_attempts"] = write_attempts
        evidence["checks"]["get_only_network"] = (
            write_attempts == []
        )
        evidence["production_modified"] = False
        evidence["real_confluence_write_invoked"] = False
        evidence["state_created"] = C4F_STATE.exists()
        evidence["finished_at_utc"] = datetime.now(
            timezone.utc
        ).isoformat()
        evidence["secrets"] = {
            "api_token_recorded": False,
            "authorization_header_recorded": False,
        }

        RUNS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        evidence_path = (
            RUNS_DIR
            / (
                run_id
                + "_real_confluence_readonly_endpoint_visibility_anatomy.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite diagnostic evidence"
            )

        evidence_path.write_text(
            json.dumps(
                evidence,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )

        print()
        print(
            "Evidence:",
            evidence_path.relative_to(
                ROOT
            ),
        )
        print(
            "Evidence SHA256:",
            digest(evidence_path),
        )
        print(
            "Network write attempts:",
            write_attempts,
        )
        print(
            "Real Confluence write invoked:",
            False,
        )
        print(
            "Production modified:",
            False,
        )
        print(
            "C4F state exists:",
            C4F_STATE.exists(),
        )

    if evidence["status"] == "DIAGNOSTIC_COMPLETE":
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
