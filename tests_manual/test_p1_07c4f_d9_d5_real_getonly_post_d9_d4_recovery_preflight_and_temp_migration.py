"""
P1-07C4F-D9-D5 — REAL GET-ONLY POST-D9-D4 RECOVERY PREFLIGHT
+ TEMPORARY CHECKPOINT MIGRATION / RESUME SIMULATION

Context
-------
The historical real D9 recovery must never be rerun. It failed before state
migration and before Article POSTs. Since then:

- D9-D1 proved the 262-character regulation title exceeded the Confluence
  page-title contract and found a collision-free <=255 strategy.
- D9-D2 sealed the clean PRODUCT RED.
- D9-D3 V2 applied the guarded <=255 visible-title patch.
- D9-D4 V2 independently certified the patched production across the full
  sealed 256-document / 5,910-operation Stage4 corpus.

Current production:
    modules/confluencer.py
    SHA256 499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821

Historical real checkpoint remains:
    2 SUCCESS structural operations (page IDs 3047427, 3080230)
    2 EXHAUSTED Article operations

Purpose
-------
Perform a NEW, distinct, real GET-only eligibility check using the CURRENT
patched production and simulate the exact targeted checkpoint recovery on a
TEMPORARY state file.

REAL CONFLUENCE — GET ONLY
--------------------------
1. Authenticate.
2. Read the two historical SUCCESS pages via Confluence REST v2:
       GET /wiki/api/v2/pages/{id}
3. Prove:
   - exact page IDs;
   - exact space ID;
   - exact parent hierarchy:
         3047427 -> 2981890
         3080230 -> 3047427
   - status=current;
   - current remote titles still match the normalized historical checkpoint
     titles and have NOT already been migrated.
4. Compute all four desired titles using CURRENT production
   _confluence_visible_title().
5. Prove:
   - four distinct desired titles;
   - every desired title <=255;
   - max desired title exactly 255;
   - exactly one desired title has length 255;
   - all titles keep exact " — <reg_id>" suffix;
   - no CR/LF;
   - the two Article desired titles remain exact.
6. Search the target space through REST v2 for all four desired titles and
   prove they are currently free.
7. Construct but DO NOT SEND the two future title-only rename requests:
       PUT /wiki/api/v2/pages/{id}/title
       {"status": "current", "title": "<desired>"}
   This harness never invokes PUT/POST/PATCH/DELETE.

LOCAL TEMPORARY RECOVERY SIMULATION
-----------------------------------
8. Freeze the real checkpoint byte-for-byte.
9. Build a temporary migrated checkpoint:
   - operation keys unchanged;
   - SUCCESS rows keep page_id/status/attempts/action and only receive the
     current desired visible title plus a recovery_history snapshot;
   - exactly the two historical EXHAUSTED Article rows are explicitly re-armed
     to FAILED with attempts=0, page_id=None, action=None,
     last_http_status=None and an explicit recovery marker.
10. Run CURRENT production publish_regulation() + PublicationControlPlane
    against the TEMP state only with max_pages=2.
11. Prove:
    - exactly two delegate calls;
    - only the two Article titles are delegated;
    - both delegate parent IDs are 3080230;
    - structural SUCCESS pages are not replayed;
    - final temp state has 4 SUCCESS;
    - structural page IDs 3047427 / 3080230 are preserved;
    - all manifest titles are current desired titles;
    - recovery_history remains preserved.
12. Restart from the final temp state with max_pages=0 and prove zero replay and
    byte-identical state.

SAFETY
------
- ALL non-GET requests are blocked at requests.Session.request.
- No API token or Authorization header is written to evidence.
- Real checkpoint / backup / Stage4 / production / historical D9 evidence and
  journal are byte-immutable.
- No delete/rollback/reset is authorized.
- This is eligibility only; it is NOT permission to rerun historical D9.

Expected classification
-----------------------
REAL_POST_D9_D4_RECOVERY_PREFLIGHT_AND_TEMP_MIGRATION_GREEN
"""

from __future__ import annotations

import copy
from datetime import datetime, timezone
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"
PREPATCH_BACKUP = (
    ROOT
    / "modules"
    / "confluencer.py.p1_07c4f_d9_d3_v2_pre_patch.bak"
)

C4F_STATE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json"
)
C4F_STATE_D9_BACKUP = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json.p1_07c4f_d9_pre_recovery.bak"
)
C4F_SUBSET = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "aifmd_069A_subset_chunked.json"
)

STAGE4_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

D8_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d8_real_readonly_recovery_eligibility_and_temp_state_migration.py"
)
D8_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d8"
    / "runs"
    / "20260817T014027.614371Z_real_partial_c4f_recovery_eligibility.json"
)

D9_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9"
    / "runs"
    / "20260817T014745.255280Z_guarded_real_partial_c4f_recovery.json"
)
D9_JOURNAL = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9"
    / "real_recovery_journal.json"
)

D9_D3_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d3_v2"
    / "guarded_confluence_255_title_cap_patch_v2_evidence.json"
)
D9_D4_V2_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d4_v2_distinct_post_patch_confluence_255_title_behavioral_green.py"
)
D9_D4_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d4_v2"
    / "distinct_post_patch_confluence_255_title_behavioral_green_v2.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d5"
)
RUNS_DIR = OUTPUT_DIR / "runs"

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821",
    "modules/confluencer.py.p1_07c4f_d9_d3_v2_pre_patch.bak":
        "de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c4f/real_publication_state.json.p1_07c4f_d9_pre_recovery.bak":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    "tests_manual/test_p1_07c4f_d8_real_readonly_recovery_eligibility_and_temp_state_migration.py":
        "44f76336995230b5ff32bc359ea61e87dd60ad9c3af2d94f7077cfde54e49ba5",
    "tests_manual/test_p1_07c4f_d8/runs/20260817T014027.614371Z_real_partial_c4f_recovery_eligibility.json":
        "c2f1dfad4e61c7bb419498e18dcb19cd9b9496baefb660d2c4ad49f2483d9327",
    "tests_manual/test_p1_07c4f_d9/runs/20260817T014745.255280Z_guarded_real_partial_c4f_recovery.json":
        "d77b0994aa01cf1dc0365d9c2f468521a467be2b4bfe0e65293430aa2a3d958b",
    "tests_manual/test_p1_07c4f_d9/real_recovery_journal.json":
        "3393e3c1c1e66a992ef425b101c6291b6bcba4c4d252c56c1fd14158dc017437",
    "tests_manual/test_p1_07c4f_d9_d3_v2/guarded_confluence_255_title_cap_patch_v2_evidence.json":
        "bde84f62a9ed035bffa8807e60f1757dbc4820236215d5550f6e756ea5074b53",
    "tests_manual/test_p1_07c4f_d9_d4_v2_distinct_post_patch_confluence_255_title_behavioral_green.py":
        "476fb0c6d66f548a83ee2451bd1f2ffb73f557b3d3b7441970ca57a8b2556660",
    "tests_manual/test_p1_07c4f_d9_d4_v2/distinct_post_patch_confluence_255_title_behavioral_green_v2.json":
        "f61f1c98d60dd6007a8f673119998df97161117b7a93821518e7490b7c77fc77",
}

EXPECTED_CP_METHOD_SHA256 = (
    "9c99f58c9c53346d9bebff85a0bc498693ee72cc9e3c9fb69fa0cf44a9cc51e9"
)

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"

REG_ID = "02011L0061-20260416"
ROOT_PAGE_ID = "2981890"

EXPECTED_SUCCESS_PAGE_IDS = {
    "3047427",
    "3080230",
}
EXPECTED_PARENT_BY_PAGE_ID = {
    "3047427": ROOT_PAGE_ID,
    "3080230": "3047427",
}

SOURCE_69A = (
    "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
    "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69a > 069A"
)
SOURCE_69_DASH_A = (
    "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
    "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69-a > 069A"
)

EXPECTED_EXHAUSTED_KEYS = {
    "source:" + SOURCE_69A,
    "source:" + SOURCE_69_DASH_A,
}

EXPECTED_ARTICLE_TITLES = {
    "Article 69a : Assessment of the passport regime — " + REG_ID,
    "Article 69-a : Other review — " + REG_ID,
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def text_digest(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def canonical_json_bytes(payload: Any) -> bytes:
    return (
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n"
    ).encode("utf-8")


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


def request_get(
    session,
    url: str,
    params=None,
) -> dict[str, Any]:
    response = session.get(
        url,
        params=params,
        timeout=30,
    )

    payload = safe_json(
        response
    )

    return {
        "status_code":
            response.status_code,
        "url":
            clean_url(
                response.url
            ),
        "json":
            payload,
        "text_prefix":
            (
                None
                if payload is not None
                else response.text[:500]
            ),
    }


def v2_page_summary(
    payload: Any,
) -> dict[str, Any] | None:
    if not isinstance(
        payload,
        dict,
    ):
        return None

    version = payload.get(
        "version"
    ) or {}

    return {
        "id":
            str(
                payload.get(
                    "id"
                )
                or ""
            ),
        "status":
            str(
                payload.get(
                    "status"
                )
                or ""
            ),
        "title":
            str(
                payload.get(
                    "title"
                )
                or ""
            ),
        "space_id":
            str(
                payload.get(
                    "spaceId"
                )
                or ""
            ),
        "parent_id":
            (
                None
                if payload.get(
                    "parentId"
                )
                is None
                else str(
                    payload.get(
                        "parentId"
                    )
                )
            ),
        "version":
            version.get(
                "number"
            ),
    }


def module_cp_method_hash(
    source: str,
) -> str:
    import ast

    tree = ast.parse(
        source
    )

    classes = {
        node.name:
            node
        for node in tree.body
        if isinstance(
            node,
            ast.ClassDef,
        )
    }

    cls = classes.get(
        "PublicationControlPlane"
    )

    if cls is None:
        raise RuntimeError(
            "PublicationControlPlane missing"
        )

    method = None

    for node in cls.body:
        if (
            isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                ),
            )
            and node.name
            == "create_or_update_page"
        ):
            method = node
            break

    if method is None:
        raise RuntimeError(
            "PublicationControlPlane.create_or_update_page missing"
        )

    segment = ast.get_source_segment(
        source,
        method,
    )

    if segment is None:
        raise RuntimeError(
            "Could not recover control-plane method source"
        )

    return text_digest(
        segment
    )


class RecoveringTupleDelegate:
    def __init__(self):
        self.calls: list[
            dict[
                str,
                Any,
            ]
        ] = []
        self.counter = 0

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        self.counter += 1

        result = (
            f"d9d5-recovered-article-{self.counter}",
            "created",
        )

        self.calls.append(
            {
                "title":
                    str(
                        title
                    ),
                "body_sha256":
                    text_digest(
                        str(
                            body
                        )
                    ),
                "parent_id":
                    str(
                        parent_id
                    ),
                "result":
                    result,
            }
        )

        return result


class RestartMustNotDelegate:
    def __init__(self):
        self.calls = []

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        self.calls.append(
            {
                "title":
                    str(
                        title
                    ),
                "parent_id":
                    str(
                        parent_id
                    ),
            }
        )

        raise AssertionError(
            "Final recovered state unexpectedly replayed a delegate call"
        )


class BypassSentinel:
    def __init__(self):
        self.calls = []

    def create_or_update_page(
        self,
        *args,
        **kwargs,
    ):
        self.calls.append(
            {
                "args":
                    [
                        repr(
                            value
                        )
                        for value
                        in args
                    ],
                "kwargs":
                    {
                        str(
                            key
                        ):
                            repr(
                                value
                            )
                        for key, value
                        in kwargs.items()
                    },
            }
        )

        raise AssertionError(
            "publish_regulation bypassed supplied PublicationControlPlane"
        )


def semantic_gate() -> dict[str, bool]:
    d8 = load_json(
        D8_EVIDENCE
    )
    d9 = load_json(
        D9_EVIDENCE
    )
    d3v2 = load_json(
        D9_D3_V2_EVIDENCE
    )
    d4v2 = load_json(
        D9_D4_V2_EVIDENCE
    )

    return {
        "D8_historical_recovery_eligibility_green":
            (
                d8.get(
                    "status"
                )
                == "GREEN"
                and d8.get(
                    "classification"
                )
                == (
                    "REAL_PARTIAL_C4F_RECOVERY_PLAN_ELIGIBLE_GREEN"
                )
            ),
        "historical_D9_RED_preserved":
            (
                d9.get(
                    "status"
                )
                == "RED"
                and d9.get(
                    "classification"
                )
                == (
                    "GUARDED_REAL_PARTIAL_C4F_RECOVERY_RED"
                )
                and d9.get(
                    "c4f_state_sha256_final"
                )
                == EXPECTED_HASHES[
                    "tests_manual/test_p1_07c4f/real_publication_state.json"
                ]
            ),
        "D9_D3_V2_patch_green":
            (
                d3v2.get(
                    "status"
                )
                == "PATCH_APPLIED_GUARDED_GREEN"
                and d3v2.get(
                    "classification"
                )
                == (
                    "GUARDED_CONFLUENCE_255_VISIBLE_TITLE_CAP_PATCH_V2_GREEN"
                )
                and d3v2.get(
                    "production_sha256_final"
                )
                == EXPECTED_HASHES[
                    "modules/confluencer.py"
                ]
            ),
        "D9_D4_V2_independent_green":
            (
                d4v2.get(
                    "status"
                )
                == "GREEN"
                and d4v2.get(
                    "classification"
                )
                == (
                    "DISTINCT_POST_PATCH_CONFLUENCE_255_TITLE_BEHAVIORAL_GREEN_V2"
                )
                and d4v2.get(
                    "production_sha256_final"
                )
                == EXPECTED_HASHES[
                    "modules/confluencer.py"
                ]
                and d4v2.get(
                    "c4f_state_sha256_final"
                )
                == EXPECTED_HASHES[
                    "tests_manual/test_p1_07c4f/real_publication_state.json"
                ]
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D9-D5 — REAL GET-ONLY POST-D9-D4 RECOVERY PREFLIGHT + TEMP MIGRATION"
    )
    print("=" * 120)

    run_id = datetime.now(
        timezone.utc
    ).strftime(
        "%Y%m%dT%H%M%S.%fZ"
    )

    evidence: dict[str, Any] = {
        "phase":
            "P1-07C4F-D9-D5",
        "run_id":
            run_id,
        "status":
            "RUNNING",
        "classification":
            None,
        "checks":
            {},
        "error":
            None,
        "network_requests":
            [],
        "network_write_attempts":
            [],
        "secrets": {
            "api_token_recorded":
                False,
            "authorization_header_recorded":
                False,
        },
    }

    import requests

    original_request = (
        requests.sessions.Session.request
    )
    network_rows = []
    write_attempts = []

    def guarded_request(
        session,
        method,
        url,
        *args,
        **kwargs,
    ):
        method_upper = str(
            method
        ).upper()

        network_rows.append(
            {
                "method":
                    method_upper,
                "url":
                    clean_url(
                        url
                    ),
            }
        )

        if method_upper != "GET":
            write_attempts.append(
                {
                    "method":
                        method_upper,
                    "url":
                        clean_url(
                            url
                        ),
                }
            )

            raise AssertionError(
                "D9-D5 IS GET-ONLY; non-GET request blocked"
            )

        return original_request(
            session,
            method,
            url,
            *args,
            **kwargs,
        )

    requests.sessions.Session.request = (
        guarded_request
    )

    protected_paths = [
        PRODUCTION,
        PREPATCH_BACKUP,
        C4F_STATE,
        C4F_STATE_D9_BACKUP,
        STAGE4_SUMS,
        D8_EVIDENCE,
        D9_EVIDENCE,
        D9_JOURNAL,
        D9_D3_V2_EVIDENCE,
        D9_D4_V2_EVIDENCE,
    ]

    protected_before = {
        str(
            path
        ):
            path.read_bytes()
        for path
        in protected_paths
    }

    try:
        print()
        print(
            "1. FROZEN CURRENT PRODUCTION / RECOVERY CHAIN"
        )
        print("-" * 120)

        frozen = {}
        frozen_green = True

        for relative, expected in EXPECTED_HASHES.items():
            path = ROOT / relative

            actual = (
                digest(
                    path
                )
                if path.is_file()
                else None
            )

            passed = (
                actual
                == expected
            )

            frozen[
                relative
            ] = {
                "expected":
                    expected,
                "actual":
                    actual,
                "pass":
                    passed,
            }

            frozen_green = (
                frozen_green
                and passed
            )

            print(
                relative,
                "PASS"
                if passed
                else "FAIL",
            )

        if not frozen_green:
            raise RuntimeError(
                "Frozen current recovery chain changed"
            )

        gates = semantic_gate()

        for name, passed in gates.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            gates.values()
        ):
            raise RuntimeError(
                "Semantic recovery chain gate failed"
            )

        production_source = (
            PRODUCTION.read_text(
                encoding="utf-8"
            )
        )

        cp_hash = module_cp_method_hash(
            production_source
        )

        print(
            "PublicationControlPlane method SHA256:",
            cp_hash,
        )

        if (
            cp_hash
            != EXPECTED_CP_METHOD_SHA256
        ):
            raise RuntimeError(
                "Certified PublicationControlPlane method hash changed"
            )

        evidence[
            "frozen_hashes"
        ] = frozen
        evidence[
            "semantic_gate"
        ] = gates
        evidence[
            "control_plane_method_sha256"
        ] = cp_hash
        evidence[
            "checks"
        ][
            "frozen_current_recovery_chain_green"
        ] = True

        print()
        print(
            "2. REAL CHECKPOINT ANATOMY / CURRENT DESIRED TITLES"
        )
        print("-" * 120)

        confluencer = importlib.import_module(
            "modules.confluencer"
        )

        publish_regulation = (
            confluencer.publish_regulation
        )
        control_cls = (
            confluencer.PublicationControlPlane
        )
        visible_title_fn = (
            confluencer._confluence_visible_title
        )

        real_state = load_json(
            C4F_STATE
        )
        operations = (
            real_state.get(
                "operations"
            )
            or {}
        )

        success_rows = {
            key:
                row
            for key, row
            in operations.items()
            if isinstance(
                row,
                dict,
            )
            and row.get(
                "status"
            )
            == "SUCCESS"
        }

        exhausted_rows = {
            key:
                row
            for key, row
            in operations.items()
            if isinstance(
                row,
                dict,
            )
            and row.get(
                "status"
            )
            == "EXHAUSTED"
        }

        page_ids = {
            str(
                row.get(
                    "page_id"
                )
            )
            for row
            in success_rows.values()
        }

        state_shape_green = (
            real_state.get(
                "schema_version"
            )
            == 1
            and len(
                operations
            )
            == 4
            and len(
                success_rows
            )
            == 2
            and len(
                exhausted_rows
            )
            == 2
            and page_ids
            == EXPECTED_SUCCESS_PAGE_IDS
            and set(
                exhausted_rows
            )
            == EXPECTED_EXHAUSTED_KEYS
        )

        print(
            "operations:",
            len(
                operations
            ),
        )
        print(
            "SUCCESS:",
            len(
                success_rows
            ),
        )
        print(
            "EXHAUSTED:",
            len(
                exhausted_rows
            ),
        )
        print(
            "SUCCESS page IDs:",
            sorted(
                page_ids
            ),
        )
        print(
            "real state exact shape:",
            "PASS"
            if state_shape_green
            else "FAIL",
        )

        if not state_shape_green:
            raise RuntimeError(
                "Historical real checkpoint no longer has exact 2 SUCCESS + 2 EXHAUSTED shape"
            )

        desired_title_by_key = {
            key:
                visible_title_fn(
                    str(
                        row.get(
                            "title"
                        )
                        or ""
                    ),
                    REG_ID,
                )
            for key, row
            in operations.items()
        }

        desired_lengths = {
            key:
                len(
                    title
                )
            for key, title
            in desired_title_by_key.items()
        }

        article_desired = {
            desired_title_by_key[
                key
            ]
            for key
            in EXPECTED_EXHAUSTED_KEYS
        }

        title_contract_checks = {
            "four_distinct_titles":
                len(
                    set(
                        desired_title_by_key.values()
                    )
                )
                == 4,
            "all_titles_255_or_less":
                all(
                    length
                    <= 255
                    for length
                    in desired_lengths.values()
                ),
            "max_title_exact_255":
                max(
                    desired_lengths.values()
                )
                == 255,
            "exactly_one_title_at_255":
                sum(
                    1
                    for length
                    in desired_lengths.values()
                    if length
                    == 255
                )
                == 1,
            "all_titles_keep_full_reg_id_suffix":
                all(
                    title.endswith(
                        " — "
                        + REG_ID
                    )
                    for title
                    in desired_title_by_key.values()
                ),
            "all_titles_crlf_free":
                all(
                    "\r"
                    not in title
                    and "\n"
                    not in title
                    for title
                    in desired_title_by_key.values()
                ),
            "two_article_titles_exact":
                article_desired
                == EXPECTED_ARTICLE_TITLES,
        }

        for name, passed in title_contract_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        for key, title in desired_title_by_key.items():
            print(
                "operation:",
                key,
            )
            print(
                "  manifest title repr:",
                repr(
                    operations[
                        key
                    ].get(
                        "title"
                    )
                ),
            )
            print(
                "  desired title length:",
                len(
                    title
                ),
            )
            print(
                "  desired title repr:",
                repr(
                    title
                ),
            )

        if not all(
            title_contract_checks.values()
        ):
            raise RuntimeError(
                "Current desired <=255 title contract failed"
            )

        evidence[
            "desired_titles"
        ] = desired_title_by_key
        evidence[
            "desired_title_lengths"
        ] = desired_lengths
        evidence[
            "checks"
        ][
            "current_desired_255_title_contract_green"
        ] = True
        evidence[
            "checks"
        ][
            "real_partial_state_exact_shape"
        ] = True

        print()
        print(
            "3. ENVIRONMENT / AUTHENTICATION"
        )
        print("-" * 120)

        env = {
            "url":
                os.environ.get(
                    "EKB_CONFLUENCE_URL",
                    "",
                ).strip().rstrip(
                    "/"
                ),
            "space_key":
                os.environ.get(
                    "EKB_CONFLUENCE_SPACE_KEY",
                    "",
                ).strip(),
            "user":
                os.environ.get(
                    "EKB_CONFLUENCE_USER",
                    "",
                ).strip(),
            "password":
                os.environ.get(
                    "EKB_CONFLUENCE_PASSWORD",
                    "",
                ),
        }

        env_checks = {
            "url_exact":
                env[
                    "url"
                ]
                == TARGET_URL,
            "space_key_exact":
                env[
                    "space_key"
                ]
                == TARGET_SPACE_KEY,
            "user_exact":
                env[
                    "user"
                ]
                == TARGET_USER,
            "token_present":
                bool(
                    env[
                        "password"
                    ]
                ),
        }

        for name, passed in env_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        evidence[
            "environment"
        ] = {
            "url":
                env[
                    "url"
                ],
            "space_key":
                env[
                    "space_key"
                ],
            "space_id":
                TARGET_SPACE_ID,
            "user":
                env[
                    "user"
                ],
            "token_present":
                bool(
                    env[
                        "password"
                    ]
                ),
            "token_recorded":
                False,
        }

        if not all(
            env_checks.values()
        ):
            raise RuntimeError(
                "Confluence environment mismatch or token absent"
            )

        session = requests.Session()
        session.auth = (
            env[
                "user"
            ],
            env[
                "password"
            ],
        )
        session.headers.update(
            {
                "Accept":
                    "application/json",
            }
        )

        current_user = request_get(
            session,
            env[
                "url"
            ]
            + "/rest/api/user/current",
        )

        auth_green = (
            current_user[
                "status_code"
            ]
            == 200
        )

        print(
            "current user HTTP:",
            current_user[
                "status_code"
            ],
        )

        if not auth_green:
            raise RuntimeError(
                "Authentication is not GREEN"
            )

        evidence[
            "checks"
        ][
            "authenticated_current_user_200"
        ] = True
        evidence[
            "checks"
        ][
            "environment_exact"
        ] = True

        print()
        print(
            "4. REAL V2 GET-ONLY READBACK OF EXISTING SUCCESS PAGES"
        )
        print("-" * 120)

        success_remote = {}
        success_remote_green = True

        for operation_key, row in success_rows.items():
            page_id = str(
                row.get(
                    "page_id"
                )
            )

            response = request_get(
                session,
                env[
                    "url"
                ]
                + "/api/v2/pages/"
                + page_id,
            )

            page = v2_page_summary(
                response.get(
                    "json"
                )
            )

            normalized_old_title = (
                str(
                    row.get(
                        "title"
                    )
                    or ""
                )
                .replace(
                    "\r\n",
                    " ",
                )
                .replace(
                    "\r",
                    " ",
                )
                .replace(
                    "\n",
                    " ",
                )
            )

            checks = {
                "http_200":
                    response[
                        "status_code"
                    ]
                    == 200,
                "id_exact":
                    (
                        page is not None
                        and page[
                            "id"
                        ]
                        == page_id
                    ),
                "status_current":
                    (
                        page is not None
                        and page[
                            "status"
                        ]
                        == "current"
                    ),
                "space_exact":
                    (
                        page is not None
                        and page[
                            "space_id"
                        ]
                        == TARGET_SPACE_ID
                    ),
                "parent_exact":
                    (
                        page is not None
                        and page[
                            "parent_id"
                        ]
                        == EXPECTED_PARENT_BY_PAGE_ID[
                            page_id
                        ]
                    ),
                "remote_title_matches_historical_normalized_manifest":
                    (
                        page is not None
                        and page[
                            "title"
                        ]
                        == normalized_old_title
                    ),
                "remote_title_not_yet_current_desired":
                    (
                        page is not None
                        and page[
                            "title"
                        ]
                        != desired_title_by_key[
                            operation_key
                        ]
                    ),
                "version_present":
                    (
                        page is not None
                        and isinstance(
                            page[
                                "version"
                            ],
                            int,
                        )
                    ),
            }

            row_green = all(
                checks.values()
            )
            success_remote_green = (
                success_remote_green
                and row_green
            )

            success_remote[
                operation_key
            ] = {
                "state_row":
                    row,
                "remote":
                    page,
                "desired_title":
                    desired_title_by_key[
                        operation_key
                    ],
                "checks":
                    checks,
            }

            print(
                operation_key,
                "->",
                page_id,
                "PASS"
                if row_green
                else "FAIL",
            )
            print(
                "  remote title repr:",
                repr(
                    None
                    if page is None
                    else page[
                        "title"
                    ]
                ),
            )
            print(
                "  desired title length:",
                len(
                    desired_title_by_key[
                        operation_key
                    ]
                ),
            )
            print(
                "  desired title repr:",
                repr(
                    desired_title_by_key[
                        operation_key
                    ]
                ),
            )
            print(
                "  parent:",
                None
                if page is None
                else page[
                    "parent_id"
                ],
            )
            print(
                "  version:",
                None
                if page is None
                else page[
                    "version"
                ],
            )

        evidence[
            "success_page_v2_readback"
        ] = success_remote
        evidence[
            "checks"
        ][
            "two_existing_success_pages_require_current_title_migration"
        ] = success_remote_green

        if not success_remote_green:
            raise RuntimeError(
                "Existing SUCCESS page v2 readback is not compatible with recovery"
            )

        print()
        print(
            "5. V2 SPACE-WIDE AVAILABILITY OF ALL FOUR CURRENT DESIRED TITLES"
        )
        print("-" * 120)

        title_search = {}
        all_desired_titles_free = True

        for operation_key, desired_title in desired_title_by_key.items():
            response = request_get(
                session,
                env[
                    "url"
                ]
                + "/api/v2/pages",
                params={
                    "space-id":
                        TARGET_SPACE_ID,
                    "title":
                        desired_title,
                    "status":
                        "current",
                    "limit":
                        50,
                },
            )

            payload = (
                response.get(
                    "json"
                )
                or {}
            )

            results = (
                payload.get(
                    "results"
                )
                or []
            )

            exact = [
                {
                    "id":
                        str(
                            item.get(
                                "id"
                            )
                            or ""
                        ),
                    "title":
                        str(
                            item.get(
                                "title"
                            )
                            or ""
                        ),
                    "space_id":
                        str(
                            item.get(
                                "spaceId"
                            )
                            or ""
                        ),
                }
                for item
                in results
                if isinstance(
                    item,
                    dict,
                )
                and str(
                    item.get(
                        "title"
                    )
                    or ""
                )
                == desired_title
            ]

            free = (
                response[
                    "status_code"
                ]
                == 200
                and exact
                == []
            )

            all_desired_titles_free = (
                all_desired_titles_free
                and free
            )

            title_search[
                operation_key
            ] = {
                "desired_title":
                    desired_title,
                "desired_length":
                    len(
                        desired_title
                    ),
                "http_status":
                    response[
                        "status_code"
                    ],
                "exact_results":
                    exact,
                "free":
                    free,
            }

            print(
                len(
                    desired_title
                ),
                repr(
                    desired_title
                ),
                "FREE"
                if free
                else "NOT FREE",
                exact,
            )

        evidence[
            "desired_title_v2_space_search"
        ] = title_search
        evidence[
            "checks"
        ][
            "all_four_current_desired_titles_free_in_space"
        ] = all_desired_titles_free

        if not all_desired_titles_free:
            raise RuntimeError(
                "At least one CURRENT desired <=255 title already exists in target space"
            )

        print()
        print(
            "6. FUTURE TITLE-ONLY RENAME PLAN — CONSTRUCT ONLY, NO WRITE"
        )
        print("-" * 120)

        rename_plan = []

        for operation_key, row in success_rows.items():
            page_id = str(
                row.get(
                    "page_id"
                )
            )

            plan_row = {
                "operation_key":
                    operation_key,
                "page_id":
                    page_id,
                "method":
                    "PUT",
                "url":
                    env[
                        "url"
                    ]
                    + "/api/v2/pages/"
                    + page_id
                    + "/title",
                "payload": {
                    "status":
                        "current",
                    "title":
                        desired_title_by_key[
                            operation_key
                        ],
                },
            }

            rename_plan.append(
                plan_row
            )

            print(
                "PLAN ONLY:",
                plan_row[
                    "method"
                ],
                clean_url(
                    plan_row[
                        "url"
                    ]
                ),
                "title_length=",
                len(
                    plan_row[
                        "payload"
                    ][
                        "title"
                    ]
                ),
            )

        rename_plan_checks = {
            "exact_two_rename_plans":
                len(
                    rename_plan
                )
                == 2,
            "exact_page_ids":
                {
                    row[
                        "page_id"
                    ]
                    for row
                    in rename_plan
                }
                == EXPECTED_SUCCESS_PAGE_IDS,
            "all_use_v2_title_only_endpoint":
                all(
                    row[
                        "url"
                    ].endswith(
                        "/api/v2/pages/"
                        + row[
                            "page_id"
                        ]
                        + "/title"
                    )
                    for row
                    in rename_plan
                ),
            "all_payload_status_current":
                all(
                    row[
                        "payload"
                    ][
                        "status"
                    ]
                    == "current"
                    for row
                    in rename_plan
                ),
            "all_payload_titles_255_or_less":
                all(
                    len(
                        row[
                            "payload"
                        ][
                            "title"
                        ]
                    )
                    <= 255
                    for row
                    in rename_plan
                ),
            "no_write_attempted":
                write_attempts
                == [],
        }

        for name, passed in rename_plan_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            rename_plan_checks.values()
        ):
            raise RuntimeError(
                "Future title-only rename plan contract failed"
            )

        evidence[
            "future_title_only_rename_plan"
        ] = rename_plan
        evidence[
            "checks"
        ][
            "future_title_only_rename_plan_green"
        ] = True

        print()
        print(
            "7. TEMPORARY CHECKPOINT MIGRATION CONSTRUCTION"
        )
        print("-" * 120)

        migrated = copy.deepcopy(
            real_state
        )

        for operation_key, row in (
            migrated.get(
                "operations"
            )
            or {}
        ).items():
            original = copy.deepcopy(
                row
            )

            recovery_history = row.get(
                "recovery_history"
            )

            if recovery_history is None:
                recovery_history = []
            elif not isinstance(
                recovery_history,
                list,
            ):
                raise RuntimeError(
                    "Existing recovery_history is not a list for "
                    + operation_key
                )

            recovery_history.append(
                {
                    "phase":
                        "P1-07C4F-D9-D5-SIMULATION",
                    "reason":
                        (
                            "explicit recovery simulation after independently "
                            "certified <=255 Confluence title fix"
                        ),
                    "previous": {
                        key:
                            value
                        for key, value
                        in original.items()
                        if key
                        != "recovery_history"
                    },
                }
            )

            row[
                "recovery_history"
            ] = recovery_history
            row[
                "title"
            ] = desired_title_by_key[
                operation_key
            ]

            if (
                original.get(
                    "status"
                )
                == "SUCCESS"
            ):
                row[
                    "status"
                ] = "SUCCESS"
                row[
                    "attempts"
                ] = original.get(
                    "attempts"
                )
                row[
                    "page_id"
                ] = original.get(
                    "page_id"
                )
                row[
                    "action"
                ] = original.get(
                    "action"
                )
                row[
                    "last_http_status"
                ] = original.get(
                    "last_http_status"
                )
                row[
                    "last_error"
                ] = original.get(
                    "last_error"
                )

            elif (
                original.get(
                    "status"
                )
                == "EXHAUSTED"
            ):
                row[
                    "status"
                ] = "FAILED"
                row[
                    "attempts"
                ] = 0
                row[
                    "page_id"
                ] = None
                row[
                    "action"
                ] = None
                row[
                    "last_http_status"
                ] = None
                row[
                    "last_error"
                ] = (
                    "EXPLICIT_REARM_AFTER_D9_D4_CONFLUENCE_255_TITLE_FIX"
                )

            else:
                raise RuntimeError(
                    "Unexpected original state during D9-D5 migration simulation: "
                    + operation_key
                    + " -> "
                    + repr(
                        original.get(
                            "status"
                        )
                    )
                )

        migrated_ops = (
            migrated.get(
                "operations"
            )
            or {}
        )

        migrated_success = {
            key:
                row
            for key, row
            in migrated_ops.items()
            if row.get(
                "status"
            )
            == "SUCCESS"
        }

        migrated_failed = {
            key:
                row
            for key, row
            in migrated_ops.items()
            if row.get(
                "status"
            )
            == "FAILED"
        }

        migration_shape_checks = {
            "four_operations":
                len(
                    migrated_ops
                )
                == 4,
            "two_success":
                len(
                    migrated_success
                )
                == 2,
            "two_rearmed_failed":
                len(
                    migrated_failed
                )
                == 2,
            "rearmed_keys_exact":
                set(
                    migrated_failed
                )
                == EXPECTED_EXHAUSTED_KEYS,
            "success_page_ids_preserved":
                {
                    str(
                        row.get(
                            "page_id"
                        )
                    )
                    for row
                    in migrated_success.values()
                }
                == EXPECTED_SUCCESS_PAGE_IDS,
            "rearmed_attempts_zero_page_id_none":
                all(
                    row.get(
                        "attempts"
                    )
                    == 0
                    and row.get(
                        "page_id"
                    )
                    is None
                    for row
                    in migrated_failed.values()
                ),
            "all_manifest_titles_current_desired":
                all(
                    row.get(
                        "title"
                    )
                    == desired_title_by_key[
                        key
                    ]
                    for key, row
                    in migrated_ops.items()
                ),
            "all_recovery_history_present":
                all(
                    isinstance(
                        row.get(
                            "recovery_history"
                        ),
                        list,
                    )
                    and len(
                        row.get(
                            "recovery_history"
                        )
                    )
                    >= 1
                    for row
                    in migrated_ops.values()
                ),
            "operation_key_set_preserved":
                set(
                    migrated_ops
                )
                == set(
                    operations
                ),
        }

        for name, passed in migration_shape_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            migration_shape_checks.values()
        ):
            raise RuntimeError(
                "Temporary checkpoint migration shape failed"
            )

        evidence[
            "temp_migration_pre_resume"
        ] = migrated
        evidence[
            "checks"
        ][
            "targeted_temp_migration_shape_green"
        ] = True

        print()
        print(
            "8. CURRENT PATCHED CONTROL-PLANE RESUME AGAINST TEMP STATE"
        )
        print("-" * 120)

        subset_payload = load_json(
            C4F_SUBSET
        )

        subset_shape_checks = {
            "subset_is_list":
                isinstance(
                    subset_payload,
                    list,
                ),
            "subset_exact_5_chunks":
                (
                    isinstance(
                        subset_payload,
                        list,
                    )
                    and len(
                        subset_payload
                    )
                    == 5
                ),
        }

        for name, passed in subset_shape_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            subset_shape_checks.values()
        ):
            raise RuntimeError(
                "C4F AIFMD subset shape changed"
            )

        evidence[
            "c4f_subset_sha256"
        ] = digest(
            C4F_SUBSET
        )

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4f_d9_d5_migration_"
        ) as td:
            temp_state = (
                Path(
                    td
                )
                / "state.json"
            )

            temp_state.write_bytes(
                canonical_json_bytes(
                    migrated
                )
            )

            before_resume_payload = load_json(
                temp_state
            )

            delegate = (
                RecoveringTupleDelegate()
            )
            bypass = (
                BypassSentinel()
            )

            cp = control_cls(
                client=delegate,
                state_path=temp_state,
                max_pages=2,
                max_retries=2,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            result = publish_regulation(
                reg_id=REG_ID,
                json_chunked_path=C4F_SUBSET,
                client=bypass,
                root_page_id=ROOT_PAGE_ID,
                control_plane=cp,
            )

            after_resume_bytes = (
                temp_state.read_bytes()
            )
            after_resume = load_json(
                temp_state
            )
            after_ops = (
                after_resume.get(
                    "operations"
                )
                or {}
            )

            delegate_titles = [
                row[
                    "title"
                ]
                for row
                in delegate.calls
            ]

            delegate_parents = [
                row[
                    "parent_id"
                ]
                for row
                in delegate.calls
            ]

            expected_article_titles = {
                desired_title_by_key[
                    key
                ]
                for key
                in EXPECTED_EXHAUSTED_KEYS
            }

            post_resume_checks = {
                "result_all_four_created_semantics":
                    result
                    == {
                        "created":
                            4,
                        "updated":
                            0,
                        "failed":
                            0,
                    },
                "delegate_exact_two_calls":
                    len(
                        delegate.calls
                    )
                    == 2,
                "delegate_titles_exact_rearmed_articles":
                    set(
                        delegate_titles
                    )
                    == expected_article_titles,
                "delegate_parents_both_existing_chapter":
                    delegate_parents
                    == [
                        "3080230",
                        "3080230",
                    ],
                "delegate_titles_all_255_or_less":
                    all(
                        len(
                            title
                        )
                        <= 255
                        for title
                        in delegate_titles
                    ),
                "bypass_zero":
                    bypass.calls
                    == [],
                "final_four_success":
                    (
                        len(
                            after_ops
                        )
                        == 4
                        and all(
                            row.get(
                                "status"
                            )
                            == "SUCCESS"
                            for row
                            in after_ops.values()
                        )
                    ),
                "historical_success_page_ids_preserved":
                    {
                        str(
                            after_ops[
                                key
                            ].get(
                                "page_id"
                            )
                        )
                        for key
                        in migrated_success
                    }
                    == EXPECTED_SUCCESS_PAGE_IDS,
                "all_manifest_titles_current_desired":
                    all(
                        after_ops[
                            key
                        ].get(
                            "title"
                        )
                        == desired_title_by_key[
                            key
                        ]
                        for key
                        in after_ops
                    ),
                "recovery_history_preserved":
                    all(
                        isinstance(
                            row.get(
                                "recovery_history"
                            ),
                            list,
                        )
                        and len(
                            row.get(
                                "recovery_history"
                            )
                        )
                        >= 1
                        for row
                        in after_ops.values()
                    ),
            }

            for name, passed in post_resume_checks.items():
                print(
                    name + ":",
                    "PASS"
                    if passed
                    else "FAIL",
                )

            if not all(
                post_resume_checks.values()
            ):
                raise RuntimeError(
                    "Temporary migrated-state resume failed"
                )

            restart_delegate = (
                RestartMustNotDelegate()
            )
            restart_bypass = (
                BypassSentinel()
            )

            restart_cp = control_cls(
                client=restart_delegate,
                state_path=temp_state,
                max_pages=0,
                max_retries=2,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            restart_result = publish_regulation(
                reg_id=REG_ID,
                json_chunked_path=C4F_SUBSET,
                client=restart_bypass,
                root_page_id=ROOT_PAGE_ID,
                control_plane=restart_cp,
            )

            restart_bytes = (
                temp_state.read_bytes()
            )

            restart_checks = {
                "restart_result_exact":
                    restart_result
                    == result,
                "restart_delegate_zero":
                    restart_delegate.calls
                    == [],
                "restart_bypass_zero":
                    restart_bypass.calls
                    == [],
                "restart_state_byte_identical":
                    restart_bytes
                    == after_resume_bytes,
            }

            for name, passed in restart_checks.items():
                print(
                    name + ":",
                    "PASS"
                    if passed
                    else "FAIL",
                )

            if not all(
                restart_checks.values()
            ):
                raise RuntimeError(
                    "Final temp recovered-state restart is not idempotent"
                )

            evidence[
                "temp_recovery_simulation"
            ] = {
                "state_before_resume":
                    before_resume_payload,
                "result":
                    result,
                "delegate_calls":
                    delegate.calls,
                "state_after_resume":
                    after_resume,
                "state_after_resume_sha256":
                    sha256(
                        after_resume_bytes
                    ).hexdigest(),
                "post_resume_checks":
                    post_resume_checks,
                "restart_result":
                    restart_result,
                "restart_checks":
                    restart_checks,
            }

            evidence[
                "checks"
            ][
                "temp_migrated_state_resume_green"
            ] = True
            evidence[
                "checks"
            ][
                "temp_recovered_state_restart_green"
            ] = True

        print()
        print(
            "9. REAL ARTIFACT IMMUTABILITY / GET-ONLY SEAL"
        )
        print("-" * 120)

        final_checks = {
            "production_byte_identical":
                PRODUCTION.read_bytes()
                == protected_before[
                    str(
                        PRODUCTION
                    )
                ],
            "prepatch_backup_byte_identical":
                PREPATCH_BACKUP.read_bytes()
                == protected_before[
                    str(
                        PREPATCH_BACKUP
                    )
                ],
            "real_checkpoint_byte_identical":
                C4F_STATE.read_bytes()
                == protected_before[
                    str(
                        C4F_STATE
                    )
                ],
            "real_checkpoint_sha_exact":
                digest(
                    C4F_STATE
                )
                == EXPECTED_HASHES[
                    "tests_manual/test_p1_07c4f/real_publication_state.json"
                ],
            "d9_state_backup_byte_identical":
                C4F_STATE_D9_BACKUP.read_bytes()
                == protected_before[
                    str(
                        C4F_STATE_D9_BACKUP
                    )
                ],
            "stage4_sums_byte_identical":
                STAGE4_SUMS.read_bytes()
                == protected_before[
                    str(
                        STAGE4_SUMS
                    )
                ],
            "historical_d9_evidence_byte_identical":
                D9_EVIDENCE.read_bytes()
                == protected_before[
                    str(
                        D9_EVIDENCE
                    )
                ],
            "historical_d9_journal_byte_identical":
                D9_JOURNAL.read_bytes()
                == protected_before[
                    str(
                        D9_JOURNAL
                    )
                ],
            "d9_d3_v2_evidence_byte_identical":
                D9_D3_V2_EVIDENCE.read_bytes()
                == protected_before[
                    str(
                        D9_D3_V2_EVIDENCE
                    )
                ],
            "d9_d4_v2_evidence_byte_identical":
                D9_D4_V2_EVIDENCE.read_bytes()
                == protected_before[
                    str(
                        D9_D4_V2_EVIDENCE
                    )
                ],
            "network_get_only":
                write_attempts
                == [],
        }

        for name, passed in final_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            final_checks.values()
        ):
            raise RuntimeError(
                "Final real immutability / GET-only seal failed"
            )

        evidence[
            "immutability"
        ] = final_checks
        evidence[
            "checks"
        ][
            "immutability_and_get_only_green"
        ] = True

        all_green = all(
            value is True
            for value
            in evidence[
                "checks"
            ].values()
        )

        if not all_green:
            raise RuntimeError(
                "At least one D9-D5 eligibility check is RED"
            )

        evidence[
            "status"
        ] = "GREEN"
        evidence[
            "classification"
        ] = (
            "REAL_POST_D9_D4_RECOVERY_PREFLIGHT_AND_TEMP_MIGRATION_GREEN"
        )
        evidence[
            "decision"
        ] = (
            "A new guarded real recovery may be designed. It must use the "
            "two known SUCCESS page IDs, perform exactly two title-only v2 "
            "renames with independent readback, then apply the exact targeted "
            "checkpoint migration evidenced here, resume only the two re-armed "
            "Article operations, read back all four desired pages, and prove "
            "restart zero replay. Historical D9 must never be rerun; no delete "
            "or rollback is authorized."
        )

        print()
        print(
            "classification:",
            evidence[
                "classification"
            ],
        )
        print(
            "decision:",
            evidence[
                "decision"
            ],
        )

    except Exception as exc:
        evidence[
            "status"
        ] = "RED"
        evidence[
            "classification"
        ] = (
            "REAL_POST_D9_D4_RECOVERY_PREFLIGHT_OR_TEMP_MIGRATION_RED"
        )
        evidence[
            "error"
        ] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D9-D5 RED:",
            evidence[
                "error"
            ],
        )
        print(
            "No real write is authorized. Preserve production/checkpoint/"
            "historical D9 evidence exactly."
        )

    finally:
        requests.sessions.Session.request = (
            original_request
        )

        evidence[
            "network_requests"
        ] = network_rows
        evidence[
            "network_write_attempts"
        ] = write_attempts
        evidence[
            "production_sha256_final"
        ] = (
            digest(
                PRODUCTION
            )
            if PRODUCTION.is_file()
            else None
        )
        evidence[
            "c4f_state_sha256_final"
        ] = (
            digest(
                C4F_STATE
            )
            if C4F_STATE.is_file()
            else None
        )
        evidence[
            "stage4_sums_sha256_final"
        ] = (
            digest(
                STAGE4_SUMS
            )
            if STAGE4_SUMS.is_file()
            else None
        )
        evidence[
            "secrets"
        ] = {
            "api_token_recorded":
                False,
            "authorization_header_recorded":
                False,
        }
        evidence[
            "finished_at_utc"
        ] = (
            datetime.now(
                timezone.utc
            ).isoformat()
        )

        RUNS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        evidence_path = (
            RUNS_DIR
            / (
                run_id
                + "_real_post_d9_d4_recovery_preflight.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite D9-D5 evidence"
            )

        evidence_path.write_bytes(
            canonical_json_bytes(
                evidence
            )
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
            digest(
                evidence_path
            ),
        )
        print(
            "Network requests:",
            network_rows,
        )
        print(
            "Network write attempts:",
            write_attempts,
        )
        print(
            "Production SHA256:",
            evidence[
                "production_sha256_final"
            ],
        )
        print(
            "C4F state SHA256:",
            evidence[
                "c4f_state_sha256_final"
            ],
        )
        print(
            "Stage4 sums SHA256:",
            evidence[
                "stage4_sums_sha256_final"
            ],
        )

    return (
        0
        if evidence[
            "status"
        ]
        == "GREEN"
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
