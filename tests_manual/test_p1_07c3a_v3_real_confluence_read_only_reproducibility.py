from __future__ import annotations

"""
P1-07C3A V3 — REAL CONFLUENCE READ-ONLY REPRODUCIBILITY SEAL

Goal
----
Reproduce the real Confluence read path after the historical C3A V2 403,
without changing production and without any Confluence mutation.

This harness uses the real production ConfluenceClient and performs GETs only.

Frozen local product:
- patched confluencer.py independently GREEN at C2C;
- C3A V2 harness preserved immutable;
- sealed Stage4 corpus checksum file preserved.

Real target:
- base URL: https://poubelletest100.atlassian.net/wiki
- user: poubelletest100@gmail.com
- space key: ekbspace
- space id: 65718
- space name: ekb_space
- homepage id: 65825
- homepage title: ekb_space

Read-only real checks:
1. GET /wiki/rest/api/user/current
2. GET /wiki/api/v2/spaces?keys=ekbspace
3. GET /wiki/api/v2/pages/65825?body-format=storage
4. GET exact legacy production lookup:
      /wiki/rest/api/content
      ?spaceKey=ekbspace
      &title=ekb_space
      &expand=version,body.storage,ancestors
5. Call real production ConfluenceClient.get_page_by_title("ekb_space")
6. Call real production ConfluenceClient.get_root_page_id()
7. GET two future AIFMD pilot titles under the root as collision inventory.

Safety:
- client session POST/PUT/PATCH/DELETE are replaced with fail-closed sentinels;
- create_page/update_page/create_or_update_page are also fail-closed;
- no production write;
- no Stage4 invocation;
- only local evidence JSON is written.

The token/password is NEVER printed or serialized.
"""

from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import confluencer


EXPECTED_BASE_URL = "https://poubelletest100.atlassian.net/wiki"
EXPECTED_USER = "poubelletest100@gmail.com"
EXPECTED_SPACE_KEY = "ekbspace"
EXPECTED_SPACE_ID = "65718"
EXPECTED_SPACE_NAME = "ekb_space"
EXPECTED_HOMEPAGE_ID = "65825"
EXPECTED_HOMEPAGE_TITLE = "ekb_space"

PILOT_ARTICLE_TITLES = [
    "Article 69a : Assessment of the passport regime",
    "Article 69-a : Other review",
]

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "6e5ca4ddea69ededf7ab8f92ae922b29d0f8ae4a7c5188884578ec6ed647ff76",
    "modules/confluencer.py.p1_07c2b_v2_pre_patch.bak":
        "266e3e46c6cc566b4d9ebf33b8d1a837bb5cf38fc6c8420025ba898a66692805",
    "tests_manual/test_p1_07c2c_independent_post_patch_confluencer_behavioral_green.py":
        "1fdc81171d5aae925321969f3b57cfee180913f2e12e8b0d289c903216b293d0",
    "tests_manual/test_p1_07c3a_v2_real_confluence_read_only_preflight.py":
        "45db112d0582e079e000d940f412ef3717c90169ef1653a2cae8a1835e3d020c",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
}

C2C_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c2c"
    / "independent_post_patch_behavioral_green.json"
)

EXPECTED_C2C_EVIDENCE_SHA256 = (
    "42efc2a08411a1210eb0f86bbabe8d3b8b18c40339680867096f5791c1e46555"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3a_v3"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "real_confluence_read_only_reproducibility_green.json"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def c2c_gate() -> dict[str, Any]:
    if not C2C_EVIDENCE.is_file():
        return {
            "green": False,
            "reason": "C2C evidence missing",
            "sha256": None,
        }

    actual_sha = digest(C2C_EVIDENCE)
    payload = load_json(C2C_EVIDENCE)
    checks = payload.get("checks") or {}

    green = (
        actual_sha == EXPECTED_C2C_EVIDENCE_SHA256
        and payload.get("phase") == "P1-07C2C"
        and payload.get("status") == "GREEN"
        and payload.get("classification")
        == "INDEPENDENT_POST_PATCH_BEHAVIORAL_CERTIFICATION"
        and bool(checks)
        and all(value is True for value in checks.values())
        and payload.get("failures") == []
        and payload.get("production_code_modified") is False
        and payload.get("confluence_write_invoked") is False
        and payload.get("network_used") is False
        and payload.get("stage4_invoked") is False
    )

    return {
        "green": green,
        "sha256": actual_sha,
        "status": payload.get("status"),
    }


def safe_config_snapshot() -> dict[str, Any]:
    return {
        "CONFLUENCE_ENABLED": bool(config.CONFLUENCE_ENABLED),
        "CONFLUENCE_URL": str(config.CONFLUENCE_URL),
        "CONFLUENCE_SPACE_KEY": str(config.CONFLUENCE_SPACE_KEY),
        "CONFLUENCE_ROOT_TITLE": str(config.CONFLUENCE_ROOT_TITLE),
        "CONFLUENCE_USER": str(config.CONFLUENCE_USER),
        "CONFLUENCE_USER_SUFFIX": str(config.CONFLUENCE_USER_SUFFIX),
        "CONFLUENCE_VERIFY_SSL": bool(config.CONFLUENCE_VERIFY_SSL),
        "password_configured": bool(config.CONFLUENCE_PASSWORD),
        # Intentionally do not expose token/password value or length.
    }


def fail_mutation(*args, **kwargs):
    raise AssertionError(
        "P1-07C3A V3 READ-ONLY violation: mutation route invoked."
    )


def write_evidence(payload: dict[str, Any]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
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


def response_json(response) -> Any:
    try:
        return response.json()
    except Exception:
        return {
            "_non_json_body_prefix": response.text[:500],
        }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C3A V3 — REAL CONFLUENCE READ-ONLY REPRODUCIBILITY SEAL"
    )
    print("=" * 120)

    print()
    print("1. FROZEN LOCAL PRODUCT / C2C / C3A V2 FORENSIC GATES")
    print("-" * 120)

    hashes_green = True
    hash_rows = {}

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative
        actual = digest(path) if path.is_file() else None
        passed = actual == expected
        hashes_green = hashes_green and passed

        hash_rows[relative] = {
            "expected": expected,
            "actual": actual,
            "pass": passed,
        }

        print(f"{relative}: {'PASS' if passed else 'FAIL'}")
        print("  expected:", expected)
        print("  actual:  ", actual)

    c2c = c2c_gate()
    print("C2C independent GREEN gate:", c2c)

    if not (hashes_green and c2c["green"]):
        print(
            "P1-07C3A V3: ABORT — frozen local product/evidence baseline changed."
        )
        return 2

    print()
    print("2. SAFE RUNTIME CONFIGURATION")
    print("-" * 120)

    snapshot = safe_config_snapshot()

    for key, value in snapshot.items():
        print(f"{key}:", value)

    config_green = (
        snapshot["CONFLUENCE_ENABLED"] is True
        and snapshot["CONFLUENCE_URL"].rstrip("/") == EXPECTED_BASE_URL
        and snapshot["CONFLUENCE_SPACE_KEY"] == EXPECTED_SPACE_KEY
        and snapshot["CONFLUENCE_ROOT_TITLE"] == EXPECTED_HOMEPAGE_TITLE
        and snapshot["CONFLUENCE_USER"] == EXPECTED_USER
        and snapshot["password_configured"]
    )

    print("configuration target exact:", config_green)

    if not config_green:
        write_evidence(
            {
                "phase": "P1-07C3A-V3",
                "status": "CONFIG_RED",
                "hashes": hash_rows,
                "c2c_gate": c2c,
                "safe_config": snapshot,
                "network_mode": "NONE_BECAUSE_CONFIG_RED",
                "confluence_mutation_invoked": False,
            }
        )
        print(
            "P1-07C3A V3: CONFIG RED — no Confluence request was sent."
        )
        return 2

    print()
    print("3. REAL CLIENT / FAIL-CLOSED MUTATION ROUTES")
    print("-" * 120)

    client = confluencer.ConfluenceClient()

    # Block every HTTP mutation verb on this exact session.
    client._session.post = fail_mutation
    client._session.put = fail_mutation
    client._session.patch = fail_mutation
    client._session.delete = fail_mutation

    # Also block product mutation helpers.
    client.create_page = fail_mutation
    client.update_page = fail_mutation
    client.create_or_update_page = fail_mutation

    print("real client base_url:", client.base_url)
    print("real client space_key:", client.space_key)
    print("POST/PUT/PATCH/DELETE fail-closed:", True)
    print("product write helpers fail-closed:", True)

    print()
    print("4. REAL GET — AUTHENTICATED USER")
    print("-" * 120)

    user_response = client._session.get(
        f"{client.base_url}/rest/api/user/current",
        headers={"Accept": "application/json"},
        timeout=config.REQUEST_TIMEOUT,
    )
    user_status = user_response.status_code
    user_payload = response_json(user_response)

    user_green = (
        user_status == 200
        and str(user_payload.get("email", "")) == EXPECTED_USER
        and str(user_payload.get("accountStatus", "")).lower() == "active"
        and bool(user_payload.get("accountId"))
    )

    account_id = str(user_payload.get("accountId", ""))

    print("user/current HTTP:", user_status)
    print("authenticated email:", user_payload.get("email"))
    print("account status:", user_payload.get("accountStatus"))
    print("user gate:", user_green)

    print()
    print("5. REAL GET — SPACE V2")
    print("-" * 120)

    space_response = client._session.get(
        f"{client.base_url}/api/v2/spaces",
        params={
            "keys": EXPECTED_SPACE_KEY,
            "limit": 10,
        },
        headers={"Accept": "application/json"},
        timeout=config.REQUEST_TIMEOUT,
    )
    space_status = space_response.status_code
    space_payload = response_json(space_response)
    space_results = (
        space_payload.get("results", [])
        if isinstance(space_payload, dict)
        else []
    )

    exact_spaces = [
        row
        for row in space_results
        if str(row.get("key", "")) == EXPECTED_SPACE_KEY
    ]

    space_row = exact_spaces[0] if len(exact_spaces) == 1 else {}

    space_green = (
        space_status == 200
        and len(exact_spaces) == 1
        and str(space_row.get("id", "")) == EXPECTED_SPACE_ID
        and str(space_row.get("name", "")) == EXPECTED_SPACE_NAME
        and str(space_row.get("homepageId", "")) == EXPECTED_HOMEPAGE_ID
        and str(space_row.get("status", "")).lower() == "current"
        and (
            not account_id
            or str(space_row.get("spaceOwnerId", "")) == account_id
        )
    )

    print("spaces v2 HTTP:", space_status)
    print("space id:", space_row.get("id"))
    print("space key:", space_row.get("key"))
    print("space name:", space_row.get("name"))
    print("homepage id:", space_row.get("homepageId"))
    print("space gate:", space_green)

    print()
    print("6. REAL GET — HOMEPAGE V2 BY ID")
    print("-" * 120)

    page_response = client._session.get(
        f"{client.base_url}/api/v2/pages/{EXPECTED_HOMEPAGE_ID}",
        params={
            "body-format": "storage",
        },
        headers={"Accept": "application/json"},
        timeout=config.REQUEST_TIMEOUT,
    )
    page_status = page_response.status_code
    page_payload = response_json(page_response)

    page_green = (
        page_status == 200
        and str(page_payload.get("id", "")) == EXPECTED_HOMEPAGE_ID
        and str(page_payload.get("spaceId", "")) == EXPECTED_SPACE_ID
        and str(page_payload.get("title", "")) == EXPECTED_HOMEPAGE_TITLE
        and str(page_payload.get("status", "")).lower() == "current"
        and (
            not account_id
            or str(page_payload.get("ownerId", "")) == account_id
        )
    )

    print("homepage v2 HTTP:", page_status)
    print("homepage id:", page_payload.get("id"))
    print("homepage title:", page_payload.get("title"))
    print("homepage spaceId:", page_payload.get("spaceId"))
    print("homepage gate:", page_green)

    print()
    print("7. REAL GET — EXACT LEGACY PRODUCTION LOOKUP")
    print("-" * 120)

    legacy_response = client._session.get(
        client._api("content"),
        params={
            "spaceKey": EXPECTED_SPACE_KEY,
            "title": EXPECTED_HOMEPAGE_TITLE,
            "expand": "version,body.storage,ancestors",
        },
        timeout=config.REQUEST_TIMEOUT,
    )
    legacy_status = legacy_response.status_code
    legacy_payload = response_json(legacy_response)

    legacy_results = (
        legacy_payload.get("results", [])
        if isinstance(legacy_payload, dict)
        else []
    )

    legacy_exact = [
        row
        for row in legacy_results
        if (
            str(row.get("id", "")) == EXPECTED_HOMEPAGE_ID
            and str(row.get("title", "")) == EXPECTED_HOMEPAGE_TITLE
        )
    ]

    deprecation_warning = legacy_response.headers.get("Warning", "")
    deprecation_header = legacy_response.headers.get("Deprecation", "")

    legacy_green = (
        legacy_status == 200
        and len(legacy_exact) == 1
        and isinstance(legacy_exact[0].get("version"), dict)
        and int(legacy_exact[0]["version"].get("number", 0)) >= 1
        and legacy_exact[0].get("ancestors") == []
        and isinstance(
            (legacy_exact[0].get("body") or {}).get("storage"),
            dict,
        )
    )

    print("legacy exact HTTP:", legacy_status)
    print("legacy result count:", len(legacy_results))
    print("legacy exact homepage matches:", len(legacy_exact))
    print("legacy Warning header present:", bool(deprecation_warning))
    print("legacy Deprecation header present:", bool(deprecation_header))
    print("legacy exact gate:", legacy_green)

    print()
    print("8. REAL PRODUCTION CLIENT LOOKUP / ROOT RESOLUTION")
    print("-" * 120)

    production_page = client.get_page_by_title(
        EXPECTED_HOMEPAGE_TITLE
    )

    production_lookup_green = (
        isinstance(production_page, dict)
        and str(production_page.get("id", "")) == EXPECTED_HOMEPAGE_ID
        and str(production_page.get("title", "")) == EXPECTED_HOMEPAGE_TITLE
        and isinstance(production_page.get("version"), dict)
        and int(production_page["version"].get("number", 0)) >= 1
        and production_page.get("ancestors") == []
    )

    root_id = client.get_root_page_id()

    root_green = (
        str(root_id) == EXPECTED_HOMEPAGE_ID
    )

    print(
        "production get_page_by_title id:",
        production_page.get("id") if production_page else None,
    )
    print("production lookup gate:", production_lookup_green)
    print("get_root_page_id:", root_id)
    print("root resolution gate:", root_green)

    print()
    print("9. REAL GET — PILOT TITLE INVENTORY UNDER ROOT")
    print("-" * 120)

    pilot_inventory = []

    for title in PILOT_ARTICLE_TITLES:
        page = client.get_page_by_title(
            title,
            ancestor_id=EXPECTED_HOMEPAGE_ID,
        )

        row = {
            "title": title,
            "exists_under_root": page is not None,
            "page_id": str(page.get("id", "")) if page else None,
        }
        pilot_inventory.append(row)

        print(
            title,
            "->",
            "EXISTS" if page else "ABSENT",
        )

    print()
    print("10. RESULT")
    print("-" * 120)

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "c2c_independent_green":
            c2c["green"],
        "configuration_exact":
            config_green,
        "mutation_routes_fail_closed":
            True,
        "user_current_200_exact":
            user_green,
        "space_v2_200_exact":
            space_green,
        "homepage_v2_200_exact":
            page_green,
        "legacy_exact_lookup_200":
            legacy_green,
        "production_get_page_by_title_green":
            production_lookup_green,
        "production_get_root_page_id_65825":
            root_green,
        "pilot_inventory_completed":
            True,
        "get_only_network_mode":
            True,
        "no_confluence_mutation":
            True,
        "production_not_modified":
            True,
        "stage4_not_invoked":
            True,
    }

    failures = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    for name, passed in checks.items():
        print(f"{name}: {'PASS' if passed else 'FAIL'}")

    payload = {
        "phase":
            "P1-07C3A-V3",
        "status":
            "GREEN" if not failures else "RED",
        "classification":
            "REAL_CONFLUENCE_READ_ONLY_REPRODUCIBILITY_SEAL",
        "checks":
            checks,
        "failures":
            failures,
        "hashes":
            hash_rows,
        "c2c_gate":
            c2c,
        "safe_config":
            snapshot,
        "authenticated_user": {
            "email":
                user_payload.get("email"),
            "accountId":
                account_id,
            "accountStatus":
                user_payload.get("accountStatus"),
        },
        "space": {
            "http_status":
                space_status,
            "id":
                space_row.get("id"),
            "key":
                space_row.get("key"),
            "name":
                space_row.get("name"),
            "homepageId":
                space_row.get("homepageId"),
            "status":
                space_row.get("status"),
        },
        "homepage_v2": {
            "http_status":
                page_status,
            "id":
                page_payload.get("id"),
            "spaceId":
                page_payload.get("spaceId"),
            "title":
                page_payload.get("title"),
            "status":
                page_payload.get("status"),
            "version_number":
                (page_payload.get("version") or {}).get("number"),
        },
        "legacy_exact_lookup": {
            "http_status":
                legacy_status,
            "exact_match_count":
                len(legacy_exact),
            "warning_header":
                deprecation_warning,
            "deprecation_header":
                deprecation_header,
        },
        "production_lookup": {
            "page_id":
                production_page.get("id")
                if production_page
                else None,
            "root_page_id":
                root_id,
        },
        "pilot_title_presence_under_root":
            pilot_inventory,
        "network_mode":
            "GET_ONLY",
        "confluence_mutation_invoked":
            False,
        "production_code_modified":
            False,
        "stage4_invoked":
            False,
    }

    write_evidence(payload)

    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(ROOT),
    )
    print("Confluence mutation invoked:", False)
    print("Network mode:", "GET ONLY")
    print(
        "Legacy endpoint deprecation warning observed:",
        bool(deprecation_warning or deprecation_header),
    )

    if failures:
        print(
            "P1-07C3A V3: RED — preserve this read-only evidence and do not "
            "perform a real Confluence write until the failed invariant is diagnosed."
        )
        return 1

    print(
        "P1-07C3A V3: GREEN / REAL CONFLUENCE READ-ONLY REPRODUCIBILITY CERTIFIED — "
        "authentication, space discovery, homepage-by-id REST v2, the exact legacy "
        "production lookup, production get_page_by_title(), and production root "
        "resolution all succeed against the real ekbspace target using GET requests "
        "only. No Confluence mutation, production write, or Stage4 invocation occurred. "
        "The legacy content endpoint is operational but any Atlassian deprecation headers "
        "are recorded as architectural debt rather than ignored."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
