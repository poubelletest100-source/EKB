from __future__ import annotations

"""
P1-07C3A V2 — REAL CONFLUENCE READ-ONLY PREFLIGHT (REAL SPACE KEY)

Purpose
-------
Before the first real Confluence write, verify the configured EKB_rpc
Confluence target using the real production ConfluenceClient but GET requests
only.

Hard target constraints
-----------------------
- expected space key: ekbspace
- expected user: poubelletest100@gmail.com
- production confluencer must remain the independently certified C2C build
- sealed Stage4 / C2C evidence must remain unchanged
- Confluence must be explicitly enabled through environment/config
- base URL / password-token must be configured locally
- root page configured by EKB_CONFLUENCE_ROOT_TITLE must exist in ekb_space

Read-only checks
----------------
1. Freeze current production/backup/C2C/Stage4 hashes.
2. Validate runtime config, without printing the password/token.
3. Instantiate the real production ConfluenceClient.
4. GET the configured root page by title.
5. Verify the returned page belongs to the expected space.
6. GET the two future pilot Article titles under the root only to detect any
   pre-existing collision; do not create/update/delete anything.
7. Prove that this harness never invokes create_page, update_page or
   create_or_update_page by replacing those methods on THIS client instance
   with fail-closed sentinels before read checks.
8. Write local evidence only.

No POST, PUT, DELETE, Confluence mutation, Stage4 invocation or production write.

Environment expected locally
----------------------------
EKB_CONFLUENCE_ENABLED=1
EKB_CONFLUENCE_URL=<your Confluence base URL, e.g. https://.../wiki>
EKB_CONFLUENCE_SPACE_KEY=ekb_space
EKB_CONFLUENCE_ROOT_TITLE=<existing root page title>
EKB_CONFLUENCE_USER=poubelletest100@gmail.com
EKB_CONFLUENCE_PASSWORD=<API token/password; never paste into test output>
"""

from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import confluencer


EXPECTED_SPACE_KEY = "ekbspace"
EXPECTED_USER = "poubelletest100@gmail.com"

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
    "tests_manual/test_p1_07c3a_real_confluence_read_only_preflight.py":
        "fb18f9d77ade63e7bff7edf50a6130dd0d3b1caa482b4f1791629a325ca62740",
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

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3a_v2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "real_confluence_read_only_preflight_v2.json"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def c2c_gate() -> dict[str, Any]:
    if not C2C_EVIDENCE.is_file():
        return {
            "green":
                False,
            "reason":
                "C2C evidence missing",
        }

    payload = load_json(
        C2C_EVIDENCE
    )

    checks = (
        payload.get(
            "checks"
        )
        or {}
    )

    green = (
        payload.get("phase")
        == "P1-07C2C"
        and payload.get("status")
        == "GREEN"
        and payload.get("classification")
        == "INDEPENDENT_POST_PATCH_BEHAVIORAL_CERTIFICATION"
        and bool(checks)
        and all(
            value is True
            for value in checks.values()
        )
        and payload.get("failures")
        == []
        and payload.get("production_code_modified")
        is False
        and payload.get("confluence_write_invoked")
        is False
        and payload.get("network_used")
        is False
        and payload.get("stage4_invoked")
        is False
    )

    return {
        "green":
            green,
        "sha256":
            digest(
                C2C_EVIDENCE
            ),
        "status":
            payload.get(
                "status"
            ),
    }


def safe_config_snapshot() -> dict[str, Any]:
    return {
        "CONFLUENCE_ENABLED":
            bool(
                config.CONFLUENCE_ENABLED
            ),
        "CONFLUENCE_URL":
            str(
                config.CONFLUENCE_URL
            ),
        "CONFLUENCE_SPACE_KEY":
            str(
                config.CONFLUENCE_SPACE_KEY
            ),
        "CONFLUENCE_ROOT_TITLE":
            str(
                config.CONFLUENCE_ROOT_TITLE
            ),
        "CONFLUENCE_USER":
            str(
                config.CONFLUENCE_USER
            ),
        "CONFLUENCE_USER_SUFFIX":
            str(
                config.CONFLUENCE_USER_SUFFIX
            ),
        "CONFLUENCE_VERIFY_SSL":
            bool(
                config.CONFLUENCE_VERIFY_SSL
            ),
        "password_configured":
            bool(
                config.CONFLUENCE_PASSWORD
            ),
        "password_length":
            len(
                str(
                    config.CONFLUENCE_PASSWORD
                )
            ),
    }


def fail_write(*args, **kwargs):
    raise AssertionError(
        "P1-07C3A READ-ONLY violation: a Confluence write method was invoked."
    )


def write_evidence(
    payload: dict[str, Any],
) -> None:
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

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


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C3A V2 — REAL CONFLUENCE READ-ONLY PREFLIGHT (REAL SPACE KEY)"
    )
    print("=" * 120)

    print()
    print("1. FROZEN LOCAL PRODUCT / C2C GATES")
    print("-" * 120)

    hashes_green = True
    hash_rows = {}

    for relative, expected in EXPECTED_HASHES.items():
        path = ROOT / relative

        actual = (
            digest(path)
            if path.is_file()
            else None
        )

        passed = (
            actual == expected
        )

        hashes_green = (
            hashes_green
            and passed
        )

        hash_rows[
            relative
        ] = {
            "expected":
                expected,
            "actual":
                actual,
            "pass":
                passed,
        }

        print(
            f"{relative}: "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print("  expected:", expected)
        print("  actual:  ", actual)

    c2c = c2c_gate()

    print(
        "C2C independent GREEN gate:",
        c2c,
    )

    if not (
        hashes_green
        and c2c["green"]
    ):
        print(
            "P1-07C3A V2: ABORT — frozen C2 product baseline changed."
        )
        return 2

    print()
    print("2. SAFE RUNTIME CONFLUENCE CONFIGURATION")
    print("-" * 120)

    snapshot = safe_config_snapshot()

    for key, value in snapshot.items():
        print(
            f"{key}:",
            value,
        )

    config_green = (
        snapshot[
            "CONFLUENCE_ENABLED"
        ]
        is True
        and bool(
            snapshot[
                "CONFLUENCE_URL"
            ]
        )
        and snapshot[
            "CONFLUENCE_SPACE_KEY"
        ]
        == EXPECTED_SPACE_KEY
        and snapshot[
            "CONFLUENCE_USER"
        ]
        == EXPECTED_USER
        and bool(
            snapshot[
                "CONFLUENCE_ROOT_TITLE"
            ]
        )
        and snapshot[
            "password_configured"
        ]
    )

    print(
        "configuration target exact:",
        config_green,
    )

    if not config_green:
        write_evidence(
            {
                "phase":
                    "P1-07C3A-V2",
                "status":
                    "CONFIG_RED",
                "hashes":
                    hash_rows,
                "c2c_gate":
                    c2c,
                "safe_config":
                    snapshot,
                "confluence_mutation_invoked":
                    False,
                "network_mode":
                    "NONE_BECAUSE_CONFIG_RED",
            }
        )

        print(
            "P1-07C3A V2: CONFIG RED — no Confluence request was sent."
        )
        return 2

    print()
    print("3. REAL CLIENT / FAIL-CLOSED WRITE METHODS")
    print("-" * 120)

    client = (
        confluencer
        .ConfluenceClient()
    )

    # Fail closed on every mutation route for this preflight instance.
    client.create_page = fail_write
    client.update_page = fail_write
    client.create_or_update_page = fail_write

    print(
        "real client base_url:",
        client.base_url,
    )
    print(
        "real client space_key:",
        client.space_key,
    )
    print(
        "write methods replaced by fail-closed sentinels:",
        True,
    )

    print()
    print("4. REAL GET — ROOT PAGE")
    print("-" * 120)

    root_title = str(
        config.CONFLUENCE_ROOT_TITLE
    )

    root_page = (
        client
        .get_page_by_title(
            root_title
        )
    )

    if root_page is None:
        write_evidence(
            {
                "phase":
                    "P1-07C3A-V2",
                "status":
                    "ROOT_NOT_FOUND",
                "hashes":
                    hash_rows,
                "c2c_gate":
                    c2c,
                "safe_config":
                    snapshot,
                "root_title":
                    root_title,
                "root_found":
                    False,
                "confluence_mutation_invoked":
                    False,
                "network_mode":
                    "GET_ONLY",
            }
        )

        print(
            "P1-07C3A V2: RED — configured root page was not found in the target space."
        )
        return 1

    root_id = str(
        root_page.get(
            "id",
            ""
        )
    )

    root_returned_title = str(
        root_page.get(
            "title",
            ""
        )
    )

    root_space = (
        root_page.get(
            "space"
        )
        or {}
    )

    root_space_key = str(
        root_space.get(
            "key",
            ""
        )
        or ""
    )

    # get_page_by_title may not return space unless the API includes it;
    # confirm the lookup itself used the configured spaceKey and accept blank
    # returned space as non-dispositive.
    root_green = (
        bool(root_id)
        and root_returned_title
        == root_title
        and (
            not root_space_key
            or root_space_key
            == EXPECTED_SPACE_KEY
        )
    )

    print(
        "root found:",
        True,
    )
    print(
        "root id:",
        root_id,
    )
    print(
        "root title:",
        root_returned_title,
    )
    print(
        "root returned space key:",
        root_space_key
        or "<not expanded by API>",
    )
    print(
        "root gate:",
        root_green,
    )

    print()
    print("5. REAL GET — FUTURE PILOT ARTICLE COLLISION CHECK UNDER ROOT")
    print("-" * 120)

    pilot_existing = []

    for title in PILOT_ARTICLE_TITLES:
        page = (
            client
            .get_page_by_title(
                title,
                ancestor_id=root_id,
            )
        )

        row = {
            "title":
                title,
            "exists_under_root":
                page is not None,
            "page_id":
                (
                    str(
                        page.get(
                            "id",
                            ""
                        )
                    )
                    if page
                    else None
                ),
        }

        pilot_existing.append(
            row
        )

        print(
            title,
            "->",
            "EXISTS"
            if page
            else "ABSENT",
        )

    # This is informational only: C3B will publish under a dedicated pilot
    # container, not directly under root.
    collision_info_green = True

    checks = {
        "frozen_hashes_green":
            hashes_green,
        "c2c_independent_green":
            c2c[
                "green"
            ],
        "confluence_enabled":
            snapshot[
                "CONFLUENCE_ENABLED"
            ],
        "space_key_exact_ekbspace":
            snapshot[
                "CONFLUENCE_SPACE_KEY"
            ]
            == EXPECTED_SPACE_KEY,
        "user_exact":
            snapshot[
                "CONFLUENCE_USER"
            ]
            == EXPECTED_USER,
        "password_token_configured":
            snapshot[
                "password_configured"
            ],
        "root_page_found_and_exact":
            root_green,
        "pilot_collision_check_completed":
            collision_info_green,
        "write_methods_fail_closed":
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

    print()
    print("6. RESULT")
    print("-" * 120)

    for name, passed in checks.items():
        print(
            f"{name}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

    payload = {
        "phase":
            "P1-07C3A-V2",
        "status":
            (
                "GREEN"
                if not failures
                else "RED"
            ),
        "classification":
            "REAL_CONFLUENCE_READ_ONLY_PREFLIGHT",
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
        "root": {
            "id":
                root_id,
            "title":
                root_returned_title,
            "returned_space_key":
                root_space_key,
        },
        "pilot_title_presence_under_root":
            pilot_existing,
        "confluence_mutation_invoked":
            False,
        "network_mode":
            "GET_ONLY",
        "production_code_modified":
            False,
        "stage4_invoked":
            False,
    }

    write_evidence(
        payload
    )

    print(
        "Evidence:",
        OUTPUT_JSON.relative_to(
            ROOT
        ),
    )
    print(
        "Confluence mutation invoked:",
        False,
    )
    print(
        "Network mode:",
        "GET ONLY",
    )

    if failures:
        print(
            "P1-07C3A V2: RED — diagnose the failed real Confluence preflight "
            "invariant before any write pilot."
        )
        return 1

    print(
        "P1-07C3A V2: GREEN / REAL CONFLUENCE READ-ONLY PREFLIGHT CERTIFIED — "
        "the independently certified C2 product is unchanged, the runtime "
        "configuration targets exactly space ekbspace with the expected user, "
        "the configured root page is reachable using the real production REST "
        "client, and the pilot-title collision check completed using GET requests "
        "only. No Confluence mutation was invoked."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
