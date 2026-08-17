"""
P1-07C4F-D2 V2 — REAL CONFLUENCE SPACE-WIDE TITLE COLLISION ANATOMY

Purpose
-------
Diagnose the bounded real C4F partial RED after:
- 2 structural operations SUCCESS;
- Article 69a POST -> HTTP 400;
- Article 69-a POST -> HTTP 400.

This diagnostic is strictly GET-only on the network.
Any non-GET HTTP method raises immediately.

It freezes:
- C4F harness
- first pre-write C4F RED evidence
- authenticated D1 GREEN diagnostic evidence
- partial real-write C4F evidence
- partial persistent publication state

It then:
1. verifies the partial state is unchanged;
2. identifies the 2 SUCCESS and 2 failed/exhausted operations;
3. reads back the 2 SUCCESS pages;
4. searches the entire target space for the two failed Article titles;
5. determines whether existing same-title pages explain Confluence's 400.

No page, production file, or checkpoint is modified.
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
    / "test_p1_07c4f_d2"
)
RUNS_DIR = OUTPUT_DIR / "runs"

PRODUCTION = ROOT / "modules" / "confluencer.py"

C4F_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_bounded_real_confluence_batch_certification.py"
)

C4F_PREWRITE_RED_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "runs"
    / "20260817T005943.405974Z_bounded_real_confluence_batch_certification.json"
)

C4F_D1_GREEN_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d1"
    / "runs"
    / "20260817T010846.788943Z_real_confluence_readonly_endpoint_visibility_anatomy.json"
)

C4F_PARTIAL_RED_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "runs"
    / "20260817T011107.195279Z_bounded_real_confluence_batch_certification.json"
)

C4F_STATE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json"
)

C4F_D2_V1_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d2_real_confluence_space_wide_title_collision_anatomy.py"
)

C4F_D2_V1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d2"
    / "runs"
    / "20260817T011355.403340Z_space_wide_title_collision_anatomy.json"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "b055aaf523c34947aa4346800e70e215a4211ec15898babb4c60170496ed1ac7",
    "tests_manual/test_p1_07c4f_bounded_real_confluence_batch_certification.py":
        "ef0240766c8cc60444c5e85c821bed1fc077ea14123ec48c813f159a1c9f3c41",
    "tests_manual/test_p1_07c4f/runs/20260817T005943.405974Z_bounded_real_confluence_batch_certification.json":
        "6de4972da353a4ac7e6371e91e289db1359ea132251e7786e1c891cd9be9c463",
    "tests_manual/test_p1_07c4f_d1/runs/20260817T010846.788943Z_real_confluence_readonly_endpoint_visibility_anatomy.json":
        "8c3b56c3d09e23e631f6ec5c18a861cff5635bd0464d12495a0b74cefb4e3898",
    "tests_manual/test_p1_07c4f/runs/20260817T011107.195279Z_bounded_real_confluence_batch_certification.json":
        "290bc86370afe428cd883089b1af50a05d4285fae5693633153994a98db844cf",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c4f_d2_real_confluence_space_wide_title_collision_anatomy.py":
        "92b845d9755f995c50892850018405f5a10d717340cd4e6b24db672c8557af09",
    "tests_manual/test_p1_07c4f_d2/runs/20260817T011355.403340Z_space_wide_title_collision_anatomy.json":
        "dea636ee4acce94ae5228388163edfffd17e870f3137f3de5f45c25a7930e8a1",
}

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"

EXPECTED_FAILED_TITLES = {
    "Article 69a : Assessment of the passport regime",
    "Article 69-a : Other review",
}

# Historical C3B pilot IDs are used only as strengthening oracles.
HISTORICAL_PILOT_ARTICLE_IDS = {
    "Article 69a : Assessment of the passport regime":
        "3080195",
    "Article 69-a : Other review":
        "3080211",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(encoding="utf-8")
    )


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


def safe_json(response) -> Any:
    try:
        return response.json()
    except Exception:
        return None


def summarize_page(payload: Any) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None

    space = payload.get("space")
    ancestors = payload.get("ancestors") or []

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
            for row in ancestors
            if isinstance(row, dict)
        ],
        "version": (
            payload.get("version") or {}
        ).get("number"),
    }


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


def exact_v1_title_results(
    row: dict[str, Any],
    title: str,
) -> list[dict[str, Any]]:
    payload = row.get("json")
    if not isinstance(payload, dict):
        return []

    results = payload.get("results")
    if not isinstance(results, list):
        return []

    return [
        summarize_page(item)
        for item in results
        if (
            isinstance(item, dict)
            and str(item.get("title")) == title
        )
    ]


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D2 V2 — REAL CONFLUENCE SPACE-WIDE TITLE COLLISION ANATOMY"
    )
    print("=" * 120)

    run_id = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S.%fZ")

    evidence: dict[str, Any] = {
        "phase": "P1-07C4F-D2-V2",
        "run_id": run_id,
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "network_requests": [],
        "network_write_attempts": [],
        "error": None,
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
        print("1. FROZEN PARTIAL-RED CHAIN")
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

            frozen_green = (
                frozen_green
                and passed
            )

            print(
                relative,
                "PASS" if passed else "FAIL",
            )

        evidence["frozen"] = frozen
        evidence["checks"][
            "frozen_partial_red_chain"
        ] = frozen_green

        if not frozen_green:
            raise RuntimeError(
                "Frozen C4F partial-RED chain changed"
            )

        d2_v1_payload = load_json(
            C4F_D2_V1_EVIDENCE
        )
        d2_v1_green = (
            d2_v1_payload.get("phase")
            == "P1-07C4F-D2"
            and d2_v1_payload.get("status")
            == "HARNESS_RED"
            and d2_v1_payload.get("classification")
            == "C4F_D2_HARNESS_OR_PRECONDITION_RED"
            and d2_v1_payload.get("error")
            == (
                "RuntimeError: At least one successful structural page "
                "is no longer readable"
            )
            and d2_v1_payload.get("network_write_attempts")
            == []
            and d2_v1_payload.get("real_confluence_write_invoked")
            is False
            and d2_v1_payload.get("production_modified")
            is False
            and d2_v1_payload.get("state_sha256_final")
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c4f/real_publication_state.json"
            ]
        )

        evidence["d2_v1_reconciliation"] = {
            "green":
                d2_v1_green,
            "harness_sha256":
                digest(C4F_D2_V1_HARNESS),
            "evidence_sha256":
                digest(C4F_D2_V1_EVIDENCE),
            "classification":
                d2_v1_payload.get("classification"),
            "error":
                d2_v1_payload.get("error"),
            "state_sha256_final":
                d2_v1_payload.get("state_sha256_final"),
        }
        evidence["checks"][
            "d2_v1_early_abort_harness_red_frozen"
        ] = d2_v1_green

        print(
            "D2 V1 early-abort harness RED:",
            "PASS" if d2_v1_green else "FAIL",
        )

        if not d2_v1_green:
            raise RuntimeError(
                "D2 V1 historical RED reconciliation failed"
            )

        state_before_bytes = C4F_STATE.read_bytes()
        state = load_json(C4F_STATE)

        print()
        print("2. PARTIAL CHECKPOINT ANATOMY")
        print("-" * 120)

        operations = (
            state.get("operations")
            if isinstance(state, dict)
            else None
        )

        if not isinstance(operations, dict):
            raise RuntimeError(
                "C4F state operations missing"
            )

        success_rows = {
            key: row
            for key, row in operations.items()
            if isinstance(row, dict)
            and row.get("status") == "SUCCESS"
        }

        non_success_rows = {
            key: row
            for key, row in operations.items()
            if isinstance(row, dict)
            and row.get("status") != "SUCCESS"
        }

        failed_titles = {
            str(row.get("title"))
            for row in non_success_rows.values()
        }

        success_page_ids_present = all(
            bool(row.get("page_id"))
            for row in success_rows.values()
        )

        failed_page_ids_absent = all(
            row.get("page_id") is None
            for row in non_success_rows.values()
        )

        partial_shape_green = (
            state.get("schema_version") == 1
            and len(operations) == 4
            and len(success_rows) == 2
            and len(non_success_rows) == 2
            and failed_titles == EXPECTED_FAILED_TITLES
            and success_page_ids_present
            and failed_page_ids_absent
        )

        evidence["checkpoint"] = {
            "schema_version": state.get("schema_version"),
            "operation_count": len(operations),
            "success_rows": success_rows,
            "non_success_rows": non_success_rows,
            "failed_titles": sorted(failed_titles),
        }

        evidence["checks"][
            "partial_checkpoint_exact_2_success_2_article_failures"
        ] = partial_shape_green

        print(
            "operation count:",
            len(operations),
        )
        print(
            "SUCCESS count:",
            len(success_rows),
        )
        print(
            "non-SUCCESS count:",
            len(non_success_rows),
        )
        print(
            "failed titles:",
            sorted(failed_titles),
        )
        print(
            "partial checkpoint shape:",
            "PASS" if partial_shape_green else "FAIL",
        )

        if not partial_shape_green:
            raise RuntimeError(
                "Partial checkpoint shape differs from expected 2+2 C4F RED"
            )

        print()
        print("3. ENVIRONMENT")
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
        evidence["checks"][
            "environment_exact"
        ] = all(env_checks.values())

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

        current_user = request_get(
            session,
            env["url"]
            + "/rest/api/user/current",
        )

        auth_green = (
            current_user["status_code"] == 200
        )

        print()
        print("4. AUTHENTICATION")
        print("-" * 120)
        print(
            "current user HTTP:",
            current_user["status_code"],
        )

        evidence["checks"][
            "authenticated_current_user_200"
        ] = auth_green

        if not auth_green:
            raise RuntimeError(
                "Authentication no longer GREEN"
            )

        print()
        print("5. READ-BACK OF THE TWO SUCCESS PAGES")
        print("-" * 120)

        success_readback = {}
        success_green = True

        for operation_key, row in success_rows.items():
            page_id = str(row["page_id"])

            remote = request_get(
                session,
                env["url"]
                + "/rest/api/content/"
                + page_id,
                params={
                    "expand":
                        "space,ancestors,version"
                },
            )

            page = summarize_page(
                remote.get("json")
            )

            checks = {
                "http_200":
                    remote["status_code"] == 200,
                "id_exact":
                    page is not None
                    and str(page.get("id"))
                    == page_id,
                "title_exact":
                    page is not None
                    and str(page.get("title"))
                    == str(row.get("title")),
                "space_exact":
                    page is not None
                    and str(page.get("spaceId"))
                    == TARGET_SPACE_ID,
            }

            row_green = all(
                checks.values()
            )
            success_green = (
                success_green
                and row_green
            )

            success_readback[
                operation_key
            ] = {
                "state_row": row,
                "remote": page,
                "checks": checks,
            }

            print(
                operation_key,
                "->",
                page_id,
                "PASS" if row_green else "FAIL",
            )

        evidence["success_readback"] = success_readback
        evidence["checks"][
            "two_success_pages_strict_readback_green"
        ] = success_green

        # V2 deliberately does NOT abort here. D2 V1 proved that a strict
        # structural read-back mismatch can prevent the actual Article-title
        # collision anatomy from running. The two structural rows are retained
        # verbatim in evidence, but collision diagnosis must continue.
        strict_readback_failures = {
            operation_key: [
                name
                for name, passed
                in row["checks"].items()
                if not passed
            ]
            for operation_key, row
            in success_readback.items()
            if not all(
                row["checks"].values()
            )
        }

        evidence["success_readback_strict_failures"] = (
            strict_readback_failures
        )

        print(
            "strict structural readback overall:",
            "PASS" if success_green else "DIAGNOSTIC MISMATCH",
        )
        print(
            "strict readback failures:",
            strict_readback_failures,
        )

        print()
        print("6. SPACE-WIDE SEARCH FOR FAILED ARTICLE TITLES")
        print("-" * 120)

        collisions = {}

        for title in sorted(failed_titles):
            search = request_get(
                session,
                env["url"]
                + "/rest/api/content",
                params={
                    "spaceKey":
                        TARGET_SPACE_KEY,
                    "title":
                        title,
                    "type":
                        "page",
                    "status":
                        "current",
                    "expand":
                        "space,ancestors,version",
                    "limit":
                        50,
                },
            )

            rows = exact_v1_title_results(
                search,
                title,
            )

            state_rows_for_title = [
                row
                for row in non_success_rows.values()
                if str(row.get("title")) == title
            ]

            failed_parent_ids = sorted(
                {
                    str(row.get("parent_id"))
                    for row in state_rows_for_title
                }
            )

            historical_id = (
                HISTORICAL_PILOT_ARTICLE_IDS.get(
                    title
                )
            )

            historical_id_seen = any(
                str(row.get("id"))
                == historical_id
                for row in rows
            )

            historical_direct = request_get(
                session,
                env["url"]
                + "/rest/api/content/"
                + historical_id,
                params={
                    "expand":
                        "space,ancestors,version"
                },
            )

            historical_direct_page = (
                summarize_page(
                    historical_direct.get("json")
                )
            )

            historical_direct_exact = (
                historical_direct["status_code"] == 200
                and historical_direct_page is not None
                and str(
                    historical_direct_page.get("id")
                )
                == historical_id
                and str(
                    historical_direct_page.get("title")
                )
                == title
                and str(
                    historical_direct_page.get("spaceId")
                )
                == TARGET_SPACE_ID
            )

            existing_different_parent = any(
                (
                    str(row.get("parentId"))
                    not in failed_parent_ids
                )
                and (
                    not set(
                        row.get("ancestor_ids")
                        or []
                    ).intersection(
                        set(failed_parent_ids)
                    )
                )
                for row in rows
            )

            collision_green = (
                search["status_code"] == 200
                and len(rows) >= 1
                and historical_id_seen
                and historical_direct_exact
                and existing_different_parent
            )

            collisions[title] = {
                "http_status":
                    search["status_code"],
                "failed_parent_ids":
                    failed_parent_ids,
                "exact_space_results":
                    rows,
                "historical_pilot_page_id":
                    historical_id,
                "historical_pilot_id_seen":
                    historical_id_seen,
                "historical_direct_status":
                    historical_direct["status_code"],
                "historical_direct_page":
                    historical_direct_page,
                "historical_direct_exact":
                    historical_direct_exact,
                "existing_same_title_outside_failed_parent":
                    existing_different_parent,
                "collision_confirmed":
                    collision_green,
            }

            print(
                title,
            )
            print(
                "  exact results:",
                rows,
            )
            print(
                "  failed parent(s):",
                failed_parent_ids,
            )
            print(
                "  historical pilot ID seen:",
                historical_id_seen,
            )
            print(
                "  historical direct:",
                historical_direct["status_code"],
                historical_direct_page,
            )
            print(
                "  historical direct exact:",
                historical_direct_exact,
            )
            print(
                "  collision confirmed:",
                collision_green,
            )

        evidence["title_collisions"] = collisions

        all_collisions_confirmed = (
            set(collisions)
            == EXPECTED_FAILED_TITLES
            and all(
                row["collision_confirmed"]
                is True
                for row in collisions.values()
            )
        )

        evidence["checks"][
            "both_article_space_wide_title_collisions_confirmed"
        ] = all_collisions_confirmed

        print()
        print("7. CLASSIFICATION")
        print("-" * 120)

        if all_collisions_confirmed:
            classification = (
                "CONFLUENCE_SPACE_WIDE_ARTICLE_TITLE_COLLISION_CONFIRMED"
            )
            implication = (
                "The two HTTP 400 Article creates are explained by existing "
                "same-title pages already present in ekbspace from the earlier "
                "pilot. Do not patch PublicationControlPlane. The next change "
                "must target the Confluence page-title identity/naming contract. "
                "Any strict structural read-back mismatch from D2 V1/V2 remains "
                "a separate diagnostic observation and does not invalidate the "
                "space-wide Article-title collision proof."
            )
        else:
            classification = (
                "ARTICLE_HTTP_400_CAUSE_NOT_FULLY_CONFIRMED"
            )
            implication = (
                "Do not resume C4F. Capture the exact Confluence 400 response "
                "body or continue read-only diagnostics before any patch."
            )

        state_after_bytes = C4F_STATE.read_bytes()
        state_unchanged = (
            state_after_bytes
            == state_before_bytes
        )

        evidence["checks"][
            "checkpoint_byte_identical_after_diagnostic"
        ] = state_unchanged
        evidence["classification"] = classification
        evidence["status"] = "DIAGNOSTIC_COMPLETE"
        evidence["implication"] = implication

        print(
            "classification:",
            classification,
        )
        print(
            "implication:",
            implication,
        )
        print(
            "checkpoint unchanged:",
            state_unchanged,
        )

    except Exception as exc:
        evidence["status"] = "HARNESS_RED"
        evidence["classification"] = (
            "C4F_D2_HARNESS_OR_PRECONDITION_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D2 HARNESS RED:",
            evidence["error"],
        )

    finally:
        requests.sessions.Session.request = (
            original_request
        )

        evidence["network_requests"] = network_rows
        evidence["network_write_attempts"] = write_attempts
        evidence["checks"]["get_only_network"] = (
            write_attempts == []
        )
        evidence["production_modified"] = False
        evidence["real_confluence_write_invoked"] = False
        evidence["state_sha256_final"] = (
            digest(C4F_STATE)
            if C4F_STATE.is_file()
            else None
        )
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
                + "_space_wide_title_collision_anatomy_v2.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite D2 evidence"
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
            evidence_path.relative_to(ROOT),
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
            "C4F state SHA256:",
            (
                digest(C4F_STATE)
                if C4F_STATE.is_file()
                else None
            ),
        )

    if evidence["status"] == "DIAGNOSTIC_COMPLETE":
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
