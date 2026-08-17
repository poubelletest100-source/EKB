"""
P1-07C4F-D9 — GUARDED REAL PARTIAL C4F RECOVERY

REAL MUTATION STEP.
Run only after D8 = REAL_PARTIAL_C4F_RECOVERY_PLAN_ELIGIBLE_GREEN.

Exact intended real mutations
-----------------------------
1. PUT page 3047427:
   rename the already-created regulation page to its D6 space-unique title,
   using REST v1 with version = current version + 1 and the exact current
   body.storage copied through unchanged.

2. PUT page 3080230:
   same for the already-created chapter page.

3. Atomically migrate the REAL PublicationControlPlane checkpoint exactly as
   proven by D8:
   - preserve all 4 operation keys;
   - preserve the two SUCCESS page IDs/actions/attempt facts;
   - change all manifest titles to the D6 visible-title contract;
   - explicitly re-arm ONLY the two proven root-cause-fixed EXHAUSTED Article
     rows as FAILED attempts=0/page_id=None;
   - preserve previous rows in recovery_history.

4. Resume patched publish_regulation with REAL PublicationControlPlane,
   max_pages=2:
   - exactly the 2 Article operations are eligible;
   - the 2 historical SUCCESS operations must not replay;
   - a REST delegate performs idempotent exact-title lookup before POST.

5. Independently GET/read back all 4 pages.

6. Restart against the final state with max_pages=0 and a delegate that raises
   if called; prove zero replay and byte-identical state.

Safety
------
- No DELETE.
- No PATCH.
- No rollback.
- No silent state reset.
- No automatic rerun after any RED.
- Persistent D9 journal is updated after each consequential phase.
- Immutable run evidence is always written.
- The original real C4F state is backed up before any remote mutation.
- Production / Stage4 are read-only.

Required acknowledgements
-------------------------
EKB_C4F_D9_REAL_RECOVERY_ACK=YES
EKB_C4F_D9_STATE_MIGRATION_ACK=YES

Expected final classification
-----------------------------
GUARDED_REAL_PARTIAL_C4F_RECOVERY_GREEN
"""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import copy
import html
import importlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"

PRODUCTION_BACKUP = (
    ROOT
    / "modules"
    / "confluencer.py.p1_07c4f_d6_pre_patch.bak"
)

STAGE4_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

C4F_STATE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json"
)

C4F_STATE_BACKUP = (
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

D7_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d7"
    / "distinct_post_patch_space_unique_title_behavioral_green.json"
)

D6_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d6"
    / "guarded_space_unique_title_patch_evidence.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9"
)

RUNS_DIR = OUTPUT_DIR / "runs"

JOURNAL = (
    OUTPUT_DIR
    / "real_recovery_journal.json"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952",
    "modules/confluencer.py.p1_07c4f_d6_pre_patch.bak":
        "b055aaf523c34947aa4346800e70e215a4211ec15898babb4c60170496ed1ac7",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c4f_d8_real_readonly_recovery_eligibility_and_temp_state_migration.py":
        "44f76336995230b5ff32bc359ea61e87dd60ad9c3af2d94f7077cfde54e49ba5",
    "tests_manual/test_p1_07c4f_d8/runs/20260817T014027.614371Z_real_partial_c4f_recovery_eligibility.json":
        "c2f1dfad4e61c7bb419498e18dcb19cd9b9496baefb660d2c4ad49f2483d9327",
    "tests_manual/test_p1_07c4f_d7/distinct_post_patch_space_unique_title_behavioral_green.json":
        "9ba5d436d3a319ba900fc66398ab5565a62115c89338561ca3773d6050e7ac56",
    "tests_manual/test_p1_07c4f_d6/guarded_space_unique_title_patch_evidence.json":
        "1055a1452331ac8b9b928a69615d26708a4a00649a2e0151d0201c9abc16e3da",
}

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"

REG_ID = "02011L0061-20260416"
PILOT_PAGE_ID = "2981890"

REGULATION_PAGE_ID = "3047427"
CHAPTER_PAGE_ID = "3080230"

EXPECTED_SUCCESS_PAGE_IDS = {
    REGULATION_PAGE_ID,
    CHAPTER_PAGE_ID,
}

SOURCE_69A = (
    "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
    "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69a > 069A"
)

SOURCE_69_DASH_A = (
    "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
    "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69-a > 069A"
)

ARTICLE_KEYS = {
    "source:" + SOURCE_69A,
    "source:" + SOURCE_69_DASH_A,
}


def now_utc() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def sha_text(value: str) -> str:
    return sha256(
        str(value).encode("utf-8")
    ).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def canonical_json_bytes(
    payload: Any,
) -> bytes:
    return (
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n"
    ).encode("utf-8")


def atomic_write_bytes(
    path: Path,
    data: bytes,
) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    fd, temp_name = (
        tempfile.mkstemp(
            prefix=(
                path.name
                + "."
            ),
            suffix=".tmp",
            dir=str(
                path.parent
            ),
        )
    )

    temp_path = Path(
        temp_name
    )

    try:
        with os.fdopen(
            fd,
            "wb",
        ) as handle:
            handle.write(
                data
            )
            handle.flush()
            os.fsync(
                handle.fileno()
            )

        os.replace(
            temp_path,
            path,
        )

    finally:
        if temp_path.exists():
            temp_path.unlink()


def atomic_write_json(
    path: Path,
    payload: Any,
) -> None:
    atomic_write_bytes(
        path,
        canonical_json_bytes(
            payload
        ),
    )


def clean_url(
    url: str,
) -> str:
    parsed = urlparse(
        str(url)
    )

    if (
        parsed.scheme
        and parsed.netloc
    ):
        return (
            parsed.scheme
            + "://"
            + parsed.netloc
            + parsed.path
        )

    return str(
        url
    ).split(
        "?",
        1,
    )[0]


def safe_json(
    response,
) -> Any:
    try:
        return (
            response.json()
        )
    except Exception:
        return None


def exact_title_results(
    payload: Any,
    title: str,
) -> list[dict[str, Any]]:
    if not isinstance(
        payload,
        dict,
    ):
        return []

    rows = payload.get(
        "results"
    )

    if not isinstance(
        rows,
        list,
    ):
        return []

    return [
        row
        for row in rows
        if (
            isinstance(
                row,
                dict,
            )
            and str(
                row.get(
                    "title"
                )
            )
            == title
        )
    ]


def v1_page_summary(
    payload: Any,
) -> dict[str, Any] | None:
    if not isinstance(
        payload,
        dict,
    ):
        return None

    space = (
        payload.get(
            "space"
        )
        or {}
    )
    ancestors = (
        payload.get(
            "ancestors"
        )
        or []
    )
    version = (
        payload.get(
            "version"
        )
        or {}
    )
    body = (
        payload.get(
            "body"
        )
        or {}
    )
    storage = (
        body.get(
            "storage"
        )
        or {}
    )

    return {
        "id":
            payload.get(
                "id"
            ),
        "type":
            payload.get(
                "type"
            ),
        "title":
            payload.get(
                "title"
            ),
        "status":
            payload.get(
                "status"
            ),
        "space_id":
            space.get(
                "id"
            ),
        "space_key":
            space.get(
                "key"
            ),
        "ancestor_ids": [
            str(
                row.get(
                    "id"
                )
            )
            for row in ancestors
            if isinstance(
                row,
                dict,
            )
        ],
        "version":
            version.get(
                "number"
            ),
        "body_storage_value":
            storage.get(
                "value"
            ),
        "body_storage_representation":
            storage.get(
                "representation"
            ),
    }


def body_plain_text(
    storage_value: str,
) -> str:
    value = str(
        storage_value
    )

    value = re.sub(
        r"<br\s*/?>",
        "\n",
        value,
        flags=re.IGNORECASE,
    )

    value = re.sub(
        r"<[^>]+>",
        " ",
        value,
    )

    value = html.unescape(
        value
    )

    return " ".join(
        value.split()
    )


def update_journal(
    journal: dict[str, Any],
    phase: str,
    **details,
) -> None:
    journal["phase"] = phase
    journal["updated_at_utc"] = (
        now_utc()
    )

    journal.setdefault(
        "history",
        [],
    ).append(
        {
            "phase":
                phase,
            "at_utc":
                journal[
                    "updated_at_utc"
                ],
            "details":
                details,
        }
    )

    atomic_write_json(
        JOURNAL,
        journal,
    )


class RealArticleRestDelegate:
    """
    Delegate used by PublicationControlPlane for the two Article operations.

    Idempotency:
    - exact-title GET first;
    - if one exact page already exists under the expected parent, return it
      without POST (recovery from "server created, response lost");
    - if no exact page exists, POST once;
    - unexpected title ownership/parent shape is an error.
    """

    def __init__(
        self,
        session,
        base_url: str,
        space_key: str,
        journal: dict[str, Any],
    ):
        self.session = session
        self.base_url = (
            base_url.rstrip(
                "/"
            )
        )
        self.space_key = (
            space_key
        )
        self.journal = (
            journal
        )
        self.calls: list[
            dict[str, Any]
        ] = []

    def _lookup(
        self,
        title: str,
    ) -> list[dict[str, Any]]:
        response = (
            self.session.get(
                self.base_url
                + "/rest/api/content",
                params={
                    "spaceKey":
                        self.space_key,
                    "title":
                        title,
                    "type":
                        "page",
                    "status":
                        "current",
                    "expand":
                        "space,ancestors,version,body.storage",
                    "limit":
                        50,
                },
                timeout=30,
            )
        )

        response.raise_for_status()

        return exact_title_results(
            safe_json(
                response
            ),
            title,
        )

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        title = str(title)
        body = str(body)
        parent_id = str(
            parent_id
        )

        call = {
            "title":
                title,
            "parent_id":
                parent_id,
            "body_sha256":
                sha_text(
                    body
                ),
            "started_at_utc":
                now_utc(),
        }

        self.calls.append(
            call
        )

        rows = self._lookup(
            title
        )

        if len(rows) > 1:
            raise RuntimeError(
                "More than one exact-title page exists in the space: "
                + repr(
                    title
                )
            )

        if len(rows) == 1:
            page = v1_page_summary(
                rows[0]
            )

            if page is None:
                raise RuntimeError(
                    "Exact-title recovery lookup returned an invalid page"
                )

            ancestors = (
                page.get(
                    "ancestor_ids"
                )
                or []
            )

            if (
                str(
                    page.get(
                        "space_id"
                    )
                )
                != TARGET_SPACE_ID
                or not ancestors
                or ancestors[-1]
                != parent_id
            ):
                raise RuntimeError(
                    "Exact-title page exists but under unexpected space/parent: "
                    + repr(
                        title
                    )
                )

            call[
                "resolution"
            ] = (
                "EXISTING_EXACT_PAGE_RECOVERED"
            )
            call[
                "page_id"
            ] = str(
                page[
                    "id"
                ]
            )

            update_journal(
                self.journal,
                "ARTICLE_EXISTING_PAGE_RECOVERED",
                title=title,
                page_id=call[
                    "page_id"
                ],
                parent_id=parent_id,
            )

            return (
                call[
                    "page_id"
                ],
                "updated",
            )

        payload = {
            "type":
                "page",
            "title":
                title,
            "space": {
                "key":
                    self.space_key,
            },
            "ancestors": [
                {
                    "id":
                        parent_id,
                }
            ],
            "body": {
                "storage": {
                    "value":
                        body,
                    "representation":
                        "storage",
                }
            },
        }

        response = (
            self.session.post(
                self.base_url
                + "/rest/api/content",
                headers={
                    "Accept":
                        "application/json",
                    "Content-Type":
                        "application/json",
                },
                json=payload,
                timeout=30,
            )
        )

        response.raise_for_status()

        created = safe_json(
            response
        )

        if not isinstance(
            created,
            dict,
        ):
            raise RuntimeError(
                "Article create returned non-JSON payload"
            )

        page_id = str(
            created.get(
                "id"
            )
            or ""
        )

        if not page_id:
            raise RuntimeError(
                "Article create response missing page id"
            )

        call[
            "resolution"
        ] = "CREATED"
        call[
            "page_id"
        ] = page_id

        update_journal(
            self.journal,
            "ARTICLE_CREATED",
            title=title,
            page_id=page_id,
            parent_id=parent_id,
        )

        return (
            page_id,
            "created",
        )


class NeverDelegate:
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
            "Final restart delegated a supposedly completed operation"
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
                            item
                        )
                        for item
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
                        for (
                            key,
                            value,
                        )
                        in kwargs.items()
                    },
            }
        )
        raise AssertionError(
            "publish_regulation bypassed supplied PublicationControlPlane"
        )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D9 — GUARDED REAL PARTIAL C4F RECOVERY"
    )
    print("=" * 120)

    run_id = (
        datetime.now(
            timezone.utc
        ).strftime(
            "%Y%m%dT%H%M%S.%fZ"
        )
    )

    evidence: dict[
        str,
        Any,
    ] = {
        "phase":
            "P1-07C4F-D9",
        "run_id":
            run_id,
        "status":
            "RUNNING",
        "classification":
            None,
        "checks":
            {},
        "network_requests":
            [],
        "network_write_attempts":
            [],
        "error":
            None,
    }

    import requests

    original_request = (
        requests.sessions.Session.request
    )

    network_rows = []
    mutation_rows = []

    def audited_network(
        session,
        method,
        url,
        *args,
        **kwargs,
    ):
        method_upper = (
            str(
                method
            ).upper()
        )

        row = {
            "method":
                method_upper,
            "url":
                clean_url(
                    str(
                        url
                    )
                ),
            "at_utc":
                now_utc(),
        }

        if method_upper not in {
            "GET",
            "PUT",
            "POST",
        }:
            mutation_rows.append(
                {
                    **row,
                    "blocked":
                        True,
                }
            )
            raise AssertionError(
                "FORBIDDEN HTTP METHOD IN D9: "
                + method_upper
                + " "
                + row[
                    "url"
                ]
            )

        if method_upper in {
            "PUT",
            "POST",
        }:
            mutation_rows.append(
                {
                    **row,
                    "blocked":
                        False,
                }
            )

        try:
            response = (
                original_request(
                    session,
                    method,
                    url,
                    *args,
                    **kwargs,
                )
            )
        except Exception as exc:
            row[
                "error"
            ] = (
                f"{type(exc).__name__}: {exc}"
            )
            network_rows.append(
                row
            )
            raise

        row[
            "status_code"
        ] = (
            response.status_code
        )
        network_rows.append(
            row
        )

        return response

    requests.sessions.Session.request = (
        audited_network
    )

    production_before = (
        PRODUCTION.read_bytes()
    )
    stage4_before = (
        STAGE4_SUMS.read_bytes()
    )
    production_backup_before = (
        PRODUCTION_BACKUP.read_bytes()
    )

    state_hash_at_start = (
        digest(
            C4F_STATE
        )
        if C4F_STATE.is_file()
        else None
    )

    journal = {
        "schema_version":
            1,
        "phase":
            "INITIALIZING",
        "run_id":
            run_id,
        "created_at_utc":
            now_utc(),
        "updated_at_utc":
            now_utc(),
        "history":
            [],
        "initial_real_state_sha256":
            state_hash_at_start,
        "production_sha256":
            (
                digest(
                    PRODUCTION
                )
            ),
        "no_delete":
            True,
        "no_rollback":
            True,
    }

    try:
        print()
        print(
            "1. OPERATOR / IMMUTABLE ARTIFACT GATES"
        )
        print("-" * 120)

        if JOURNAL.exists():
            raise RuntimeError(
                "D9 journal already exists. Do not rerun D9 automatically; "
                "preserve the existing recovery state and diagnose/resume with "
                "a distinct harness."
            )

        if C4F_STATE_BACKUP.exists():
            raise RuntimeError(
                "D9 pre-recovery state backup already exists. Refusing automatic rerun."
            )

        ack_checks = {
            "real_recovery_ack":
                os.environ.get(
                    "EKB_C4F_D9_REAL_RECOVERY_ACK",
                    "",
                )
                == "YES",
            "state_migration_ack":
                os.environ.get(
                    "EKB_C4F_D9_STATE_MIGRATION_ACK",
                    "",
                )
                == "YES",
        }

        for name, passed in ack_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            ack_checks.values()
        ):
            raise RuntimeError(
                "Required D9 operator acknowledgement missing"
            )

        frozen = {}
        frozen_green = True

        for (
            relative,
            expected,
        ) in EXPECTED_HASHES.items():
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

        evidence[
            "frozen"
        ] = frozen
        evidence[
            "checks"
        ][
            "frozen_pre_recovery_chain_green"
        ] = frozen_green

        if not frozen_green:
            raise RuntimeError(
                "Frozen pre-recovery chain changed"
            )

        d8 = load_json(
            D8_EVIDENCE
        )

        d8_green = (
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
            and d8.get(
                "network_write_attempts"
            )
            == []
            and d8.get(
                "production_sha256_final"
            )
            == EXPECTED_HASHES[
                "modules/confluencer.py"
            ]
            and d8.get(
                "c4f_state_sha256_final"
            )
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c4f/real_publication_state.json"
            ]
        )

        evidence[
            "checks"
        ][
            "d8_eligibility_green"
        ] = d8_green

        print(
            "D8 eligibility:",
            "PASS"
            if d8_green
            else "FAIL",
        )

        if not d8_green:
            raise RuntimeError(
                "D8 eligibility evidence gate failed"
            )

        env = {
            "url":
                os.environ.get(
                    "EKB_CONFLUENCE_URL",
                    "",
                )
                .strip()
                .rstrip(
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

        if not all(
            env_checks.values()
        ):
            raise RuntimeError(
                "Confluence environment mismatch"
            )

        OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        atomic_write_json(
            JOURNAL,
            journal,
        )

        update_journal(
            journal,
            "PRECONDITIONS_GREEN",
            frozen_pre_recovery_state_sha256=(
                EXPECTED_HASHES[
                    "tests_manual/test_p1_07c4f/real_publication_state.json"
                ]
            ),
        )

        C4F_STATE_BACKUP.write_bytes(
            C4F_STATE.read_bytes()
        )

        backup_green = (
            digest(
                C4F_STATE_BACKUP
            )
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c4f/real_publication_state.json"
            ]
        )

        print(
            "real state backup:",
            "PASS"
            if backup_green
            else "FAIL",
        )

        if not backup_green:
            raise RuntimeError(
                "Pre-recovery real-state backup hash mismatch"
            )

        update_journal(
            journal,
            "REAL_STATE_BACKED_UP",
            backup_path=str(
                C4F_STATE_BACKUP.relative_to(
                    ROOT
                )
            ),
            backup_sha256=digest(
                C4F_STATE_BACKUP
            ),
        )

        print()
        print(
            "2. AUTH / PRE-WRITE REAL READBACK"
        )
        print("-" * 120)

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

        current_user = session.get(
            env[
                "url"
            ]
            + "/rest/api/user/current",
            timeout=30,
        )

        current_user.raise_for_status()

        confluencer = (
            importlib.import_module(
                "modules.confluencer"
            )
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

        state = load_json(
            C4F_STATE
        )
        operations = (
            state.get(
                "operations"
            )
            or {}
        )

        success_rows = {
            key:
                row
            for (
                key,
                row,
            ) in operations.items()
            if row.get(
                "status"
            )
            == "SUCCESS"
        }

        exhausted_rows = {
            key:
                row
            for (
                key,
                row,
            ) in operations.items()
            if row.get(
                "status"
            )
            == "EXHAUSTED"
        }

        state_shape_green = (
            len(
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
            and {
                str(
                    row.get(
                        "page_id"
                    )
                )
                for row
                in success_rows.values()
            }
            == EXPECTED_SUCCESS_PAGE_IDS
            and set(
                exhausted_rows
            )
            == ARTICLE_KEYS
        )

        if not state_shape_green:
            raise RuntimeError(
                "Real state no longer has the D8-certified shape"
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
            for (
                key,
                row,
            ) in operations.items()
        }

        success_key_by_page_id = {
            str(
                row[
                    "page_id"
                ]
            ):
                key
            for (
                key,
                row,
            ) in success_rows.items()
        }

        if set(
            success_key_by_page_id
        ) != EXPECTED_SUCCESS_PAGE_IDS:
            raise RuntimeError(
                "Could not map the two historical SUCCESS page IDs"
            )

        page_preflight = {}

        expected_parent = {
            REGULATION_PAGE_ID:
                PILOT_PAGE_ID,
            CHAPTER_PAGE_ID:
                REGULATION_PAGE_ID,
        }

        for page_id in [
            REGULATION_PAGE_ID,
            CHAPTER_PAGE_ID,
        ]:
            response = session.get(
                env[
                    "url"
                ]
                + "/rest/api/content/"
                + page_id,
                params={
                    "expand":
                        (
                            "space,ancestors,version,"
                            "body.storage"
                        )
                },
                timeout=30,
            )

            response.raise_for_status()

            page = v1_page_summary(
                safe_json(
                    response
                )
            )

            if page is None:
                raise RuntimeError(
                    "Pre-write page readback returned invalid JSON for "
                    + page_id
                )

            operation_key = (
                success_key_by_page_id[
                    page_id
                ]
            )

            old_manifest_title = str(
                success_rows[
                    operation_key
                ].get(
                    "title"
                )
                or ""
            )

            normalized_old = (
                old_manifest_title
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

            desired = (
                desired_title_by_key[
                    operation_key
                ]
            )

            ancestors = (
                page.get(
                    "ancestor_ids"
                )
                or []
            )

            checks = {
                "id_exact":
                    str(
                        page.get(
                            "id"
                        )
                    )
                    == page_id,
                "type_page":
                    page.get(
                        "type"
                    )
                    == "page",
                "status_current":
                    page.get(
                        "status"
                    )
                    == "current",
                "space_exact":
                    (
                        str(
                            page.get(
                                "space_id"
                            )
                        )
                        == TARGET_SPACE_ID
                        and page.get(
                            "space_key"
                        )
                        == TARGET_SPACE_KEY
                    ),
                "parent_exact":
                    (
                        bool(
                            ancestors
                        )
                        and ancestors[
                            -1
                        ]
                        == expected_parent[
                            page_id
                        ]
                    ),
                "old_title_exact":
                    page.get(
                        "title"
                    )
                    == normalized_old,
                "desired_title_not_already_set":
                    page.get(
                        "title"
                    )
                    != desired,
                "version_exact_1":
                    page.get(
                        "version"
                    )
                    == 1,
                "storage_body_present":
                    isinstance(
                        page.get(
                            "body_storage_value"
                        ),
                        str,
                    ),
                "storage_representation_exact":
                    page.get(
                        "body_storage_representation"
                    )
                    == "storage",
            }

            if not all(
                checks.values()
            ):
                raise RuntimeError(
                    "Pre-write page contract failed for "
                    + page_id
                    + ": "
                    + repr(
                        checks
                    )
                )

            page_preflight[
                page_id
            ] = {
                "operation_key":
                    operation_key,
                "page":
                    page,
                "desired_title":
                    desired,
                "body_sha256":
                    sha_text(
                        page[
                            "body_storage_value"
                        ]
                    ),
                "checks":
                    checks,
            }

            print(
                page_id,
                "preflight PASS",
                "version",
                page[
                    "version"
                ],
            )

        # D8 proved all 4 desired titles free. Recheck immediately before writes.
        desired_title_search = {}

        for (
            operation_key,
            desired_title,
        ) in desired_title_by_key.items():
            response = session.get(
                env[
                    "url"
                ]
                + "/rest/api/content",
                params={
                    "spaceKey":
                        TARGET_SPACE_KEY,
                    "title":
                        desired_title,
                    "type":
                        "page",
                    "status":
                        "current",
                    "limit":
                        50,
                },
                timeout=30,
            )

            response.raise_for_status()

            exact = exact_title_results(
                safe_json(
                    response
                ),
                desired_title,
            )

            desired_title_search[
                operation_key
            ] = [
                {
                    "id":
                        row.get(
                            "id"
                        ),
                    "title":
                        row.get(
                            "title"
                        ),
                }
                for row
                in exact
            ]

            if exact:
                raise RuntimeError(
                    "Desired D6 title is no longer free before recovery: "
                    + repr(
                        desired_title
                    )
                )

        evidence[
            "prewrite_pages"
        ] = page_preflight
        evidence[
            "prewrite_desired_title_search"
        ] = desired_title_search

        update_journal(
            journal,
            "REMOTE_PREWRITE_GREEN",
            page_ids=[
                REGULATION_PAGE_ID,
                CHAPTER_PAGE_ID,
            ],
            all_four_desired_titles_free=True,
        )

        print()
        print(
            "3. REAL VERSION-SAFE RENAME — PAGE 3047427"
        )
        print("-" * 120)

        renamed_page_ids = []

        for page_id in [
            REGULATION_PAGE_ID,
            CHAPTER_PAGE_ID,
        ]:
            pre = page_preflight[
                page_id
            ]
            page = pre[
                "page"
            ]

            payload = {
                "id":
                    page_id,
                "type":
                    "page",
                "title":
                    pre[
                        "desired_title"
                    ],
                "space": {
                    "key":
                        TARGET_SPACE_KEY,
                },
                "body": {
                    "storage": {
                        "value":
                            page[
                                "body_storage_value"
                            ],
                        "representation":
                            "storage",
                    }
                },
                "version": {
                    "number":
                        int(
                            page[
                                "version"
                            ]
                        )
                        + 1,
                },
            }

            response = session.put(
                env[
                    "url"
                ]
                + "/rest/api/content/"
                + page_id,
                headers={
                    "Accept":
                        "application/json",
                    "Content-Type":
                        "application/json",
                },
                json=payload,
                timeout=30,
            )

            response.raise_for_status()

            update_response = v1_page_summary(
                safe_json(
                    response
                )
            )

            readback_response = session.get(
                env[
                    "url"
                ]
                + "/rest/api/content/"
                + page_id,
                params={
                    "expand":
                        (
                            "space,ancestors,version,"
                            "body.storage"
                        )
                },
                timeout=30,
            )

            readback_response.raise_for_status()

            readback = v1_page_summary(
                safe_json(
                    readback_response
                )
            )

            if readback is None:
                raise RuntimeError(
                    "Post-rename readback invalid for "
                    + page_id
                )

            ancestors = (
                readback.get(
                    "ancestor_ids"
                )
                or []
            )

            checks = {
                "update_response_id_exact":
                    (
                        update_response
                        is not None
                        and str(
                            update_response.get(
                                "id"
                            )
                        )
                        == page_id
                    ),
                "title_exact":
                    readback.get(
                        "title"
                    )
                    == pre[
                        "desired_title"
                    ],
                "version_increment_exact":
                    readback.get(
                        "version"
                    )
                    == (
                        int(
                            page[
                                "version"
                            ]
                        )
                        + 1
                    ),
                "space_exact":
                    (
                        str(
                            readback.get(
                                "space_id"
                            )
                        )
                        == TARGET_SPACE_ID
                        and readback.get(
                            "space_key"
                        )
                        == TARGET_SPACE_KEY
                    ),
                "parent_preserved":
                    (
                        bool(
                            ancestors
                        )
                        and ancestors[
                            -1
                        ]
                        == expected_parent[
                            page_id
                        ]
                    ),
                "body_storage_sha_preserved":
                    sha_text(
                        readback.get(
                            "body_storage_value"
                        )
                        or ""
                    )
                    == pre[
                        "body_sha256"
                    ],
            }

            evidence.setdefault(
                "rename_results",
                {},
            )[
                page_id
            ] = {
                "desired_title":
                    pre[
                        "desired_title"
                    ],
                "pre_version":
                    page[
                        "version"
                    ],
                "post_version":
                    readback.get(
                        "version"
                    ),
                "pre_body_sha256":
                    pre[
                        "body_sha256"
                    ],
                "post_body_sha256":
                    sha_text(
                        readback.get(
                            "body_storage_value"
                        )
                        or ""
                    ),
                "checks":
                    checks,
            }

            print(
                page_id,
                "rename/readback:",
                "PASS"
                if all(
                    checks.values()
                )
                else "FAIL",
            )

            if not all(
                checks.values()
            ):
                raise RuntimeError(
                    "Post-rename readback failed for "
                    + page_id
                    + ": "
                    + repr(
                        checks
                    )
                )

            renamed_page_ids.append(
                page_id
            )

            update_journal(
                journal,
                "STRUCTURAL_PAGE_RENAMED",
                page_id=page_id,
                title=pre[
                    "desired_title"
                ],
                version=readback.get(
                    "version"
                ),
                body_sha256=sha_text(
                    readback.get(
                        "body_storage_value"
                    )
                    or ""
                ),
            )

        if renamed_page_ids != [
            REGULATION_PAGE_ID,
            CHAPTER_PAGE_ID,
        ]:
            raise RuntimeError(
                "Did not complete exactly the two planned structural renames"
            )

        print()
        print(
            "4. GUARDED REAL CHECKPOINT MIGRATION"
        )
        print("-" * 120)

        # Re-read from disk and require it is still the exact original frozen state.
        if (
            digest(
                C4F_STATE
            )
            != EXPECTED_HASHES[
                "tests_manual/test_p1_07c4f/real_publication_state.json"
            ]
        ):
            raise RuntimeError(
                "Real checkpoint changed before the explicit migration step"
            )

        original_state = load_json(
            C4F_STATE
        )
        migrated = copy.deepcopy(
            original_state
        )

        for (
            operation_key,
            row,
        ) in (
            migrated.get(
                "operations"
            )
            or {}
        ).items():
            original_row = (
                copy.deepcopy(
                    row
                )
            )

            history = row.get(
                "recovery_history"
            )

            if history is None:
                history = []

            if not isinstance(
                history,
                list,
            ):
                raise RuntimeError(
                    "Existing recovery_history is not a list for "
                    + operation_key
                )

            history.append(
                {
                    "phase":
                        "P1-07C4F-D9",
                    "at_utc":
                        now_utc(),
                    "reason":
                        (
                            "explicit guarded recovery after "
                            "space-wide title-collision root cause fixed by D6"
                        ),
                    "previous": {
                        key:
                            value
                        for (
                            key,
                            value,
                        ) in original_row.items()
                        if key
                        != "recovery_history"
                    },
                }
            )

            row[
                "recovery_history"
            ] = history
            row[
                "title"
            ] = (
                desired_title_by_key[
                    operation_key
                ]
            )

            if (
                original_row.get(
                    "status"
                )
                == "SUCCESS"
            ):
                # Preserve all historical completion facts.
                for field in [
                    "status",
                    "attempts",
                    "page_id",
                    "action",
                    "last_http_status",
                    "last_error",
                    "parent_id",
                    "operation_key",
                ]:
                    if field in original_row:
                        row[
                            field
                        ] = (
                            original_row[
                                field
                            ]
                        )

            elif (
                original_row.get(
                    "status"
                )
                == "EXHAUSTED"
                and operation_key
                in ARTICLE_KEYS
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
                    "EXPLICIT_REARM_AFTER_D6_SPACE_UNIQUE_TITLE_FIX"
                )

            else:
                raise RuntimeError(
                    "Unexpected checkpoint row during D9 migration: "
                    + operation_key
                    + " -> "
                    + repr(
                        original_row.get(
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
            for (
                key,
                row,
            ) in migrated_ops.items()
            if row.get(
                "status"
            )
            == "SUCCESS"
        }

        migrated_failed = {
            key:
                row
            for (
                key,
                row,
            ) in migrated_ops.items()
            if row.get(
                "status"
            )
            == "FAILED"
        }

        migration_checks = {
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
                == ARTICLE_KEYS,
            "historical_success_page_ids_preserved":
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
            "rearmed_attempts_zero":
                all(
                    row.get(
                        "attempts"
                    )
                    == 0
                    for row
                    in migrated_failed.values()
                ),
            "all_titles_desired":
                all(
                    row.get(
                        "title"
                    )
                    == desired_title_by_key[
                        key
                    ]
                    for (
                        key,
                        row,
                    ) in migrated_ops.items()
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
        }

        for (
            name,
            passed,
        ) in migration_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            migration_checks.values()
        ):
            raise RuntimeError(
                "Real checkpoint migration candidate failed validation"
            )

        migrated_bytes = (
            canonical_json_bytes(
                migrated
            )
        )
        migrated_sha = sha256(
            migrated_bytes
        ).hexdigest()

        update_journal(
            journal,
            "CHECKPOINT_MIGRATION_VALIDATED_PREWRITE",
            migrated_sha256=migrated_sha,
            migration_checks=migration_checks,
        )

        atomic_write_bytes(
            C4F_STATE,
            migrated_bytes,
        )

        if (
            digest(
                C4F_STATE
            )
            != migrated_sha
        ):
            raise RuntimeError(
                "Real checkpoint post-write hash differs from validated migration candidate"
            )

        update_journal(
            journal,
            "REAL_CHECKPOINT_MIGRATED",
            migrated_sha256=migrated_sha,
        )

        evidence[
            "checkpoint_migration"
        ] = {
            "pre_sha256":
                EXPECTED_HASHES[
                    "tests_manual/test_p1_07c4f/real_publication_state.json"
                ],
            "backup_sha256":
                digest(
                    C4F_STATE_BACKUP
                ),
            "migrated_sha256":
                migrated_sha,
            "checks":
                migration_checks,
        }

        print(
            "migrated real state SHA256:",
            migrated_sha,
        )

        print()
        print(
            "5. REAL BOUNDED ARTICLE RESUME — MAX 2 ELIGIBLE OPERATIONS"
        )
        print("-" * 120)

        delegate = (
            RealArticleRestDelegate(
                session=session,
                base_url=env[
                    "url"
                ],
                space_key=TARGET_SPACE_KEY,
                journal=journal,
            )
        )

        control_plane = (
            control_cls(
                client=delegate,
                state_path=C4F_STATE,
                max_pages=2,
                max_retries=2,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )
        )

        bypass = (
            BypassSentinel()
        )

        publish_result = (
            publish_regulation(
                reg_id=REG_ID,
                json_chunked_path=C4F_SUBSET,
                client=bypass,
                root_page_id=PILOT_PAGE_ID,
                control_plane=control_plane,
            )
        )

        final_state = load_json(
            C4F_STATE
        )
        final_ops = (
            final_state.get(
                "operations"
            )
            or {}
        )

        article_delegate_calls = (
            delegate.calls
        )

        resume_checks = {
            "publish_result_exact_four_created":
                publish_result
                == {
                    "created": 4,
                    "updated": 0,
                    "failed": 0,
                },
            "bypass_zero":
                bypass.calls
                == [],
            "delegate_exact_two_logical_calls":
                len(
                    article_delegate_calls
                )
                == 2,
            "delegate_titles_exact_articles":
                {
                    row[
                        "title"
                    ]
                    for row
                    in article_delegate_calls
                }
                == {
                    desired_title_by_key[
                        key
                    ]
                    for key
                    in ARTICLE_KEYS
                },
            "final_four_success":
                (
                    len(
                        final_ops
                    )
                    == 4
                    and all(
                        row.get(
                            "status"
                        )
                        == "SUCCESS"
                        for row
                        in final_ops.values()
                    )
                ),
            "structural_page_ids_preserved":
                {
                    str(
                        final_ops[
                            key
                        ].get(
                            "page_id"
                        )
                    )
                    for key
                    in migrated_success
                }
                == EXPECTED_SUCCESS_PAGE_IDS,
            "all_manifest_titles_desired":
                all(
                    final_ops[
                        key
                    ].get(
                        "title"
                    )
                    == desired_title_by_key[
                        key
                    ]
                    for key
                    in final_ops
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
                    in final_ops.values()
                ),
        }

        for (
            name,
            passed,
        ) in resume_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            resume_checks.values()
        ):
            raise RuntimeError(
                "Real bounded Article resume failed final-state validation"
            )

        final_state_after_resume_bytes = (
            C4F_STATE.read_bytes()
        )
        final_state_sha = sha256(
            final_state_after_resume_bytes
        ).hexdigest()

        update_journal(
            journal,
            "ARTICLE_RESUME_GREEN",
            publication_result=publish_result,
            delegate_calls=article_delegate_calls,
            final_state_sha256=final_state_sha,
        )

        evidence[
            "real_article_resume"
        ] = {
            "result":
                publish_result,
            "delegate_calls":
                article_delegate_calls,
            "checks":
                resume_checks,
            "final_state_sha256":
                final_state_sha,
        }

        print()
        print(
            "6. INDEPENDENT REAL READBACK — ALL 4 PAGES"
        )
        print("-" * 120)

        final_readback = {}
        readback_green = True

        for (
            operation_key,
            row,
        ) in final_ops.items():
            page_id = str(
                row.get(
                    "page_id"
                )
                or ""
            )

            if not page_id:
                raise RuntimeError(
                    "Final SUCCESS state is missing page_id for "
                    + operation_key
                )

            response = session.get(
                env[
                    "url"
                ]
                + "/rest/api/content/"
                + page_id,
                params={
                    "expand":
                        (
                            "space,ancestors,version,"
                            "body.storage"
                        )
                },
                timeout=30,
            )

            response.raise_for_status()

            page = v1_page_summary(
                safe_json(
                    response
                )
            )

            if page is None:
                raise RuntimeError(
                    "Final readback invalid JSON for "
                    + page_id
                )

            ancestors = (
                page.get(
                    "ancestor_ids"
                )
                or []
            )
            parent_id = str(
                row.get(
                    "parent_id"
                )
                or ""
            )

            body_text = (
                body_plain_text(
                    page.get(
                        "body_storage_value"
                    )
                    or ""
                )
            )

            checks = {
                "id_exact":
                    str(
                        page.get(
                            "id"
                        )
                    )
                    == page_id,
                "title_exact":
                    page.get(
                        "title"
                    )
                    == desired_title_by_key[
                        operation_key
                    ],
                "space_exact":
                    (
                        str(
                            page.get(
                                "space_id"
                            )
                        )
                        == TARGET_SPACE_ID
                        and page.get(
                            "space_key"
                        )
                        == TARGET_SPACE_KEY
                    ),
                "parent_exact":
                    (
                        bool(
                            ancestors
                        )
                        and ancestors[
                            -1
                        ]
                        == parent_id
                    ),
                "version_present":
                    isinstance(
                        page.get(
                            "version"
                        ),
                        int,
                    ),
                "body_present":
                    isinstance(
                        page.get(
                            "body_storage_value"
                        ),
                        str,
                    )
                    and bool(
                        page.get(
                            "body_storage_value"
                        )
                    ),
            }

            if operation_key in ARTICLE_KEYS:
                source_identity = (
                    operation_key[
                        len(
                            "source:"
                        ):
                    ]
                )

                checks[
                    "article_source_identity_visible_in_body"
                ] = (
                    source_identity
                    in body_text
                )

            row_green = all(
                checks.values()
            )
            readback_green = (
                readback_green
                and row_green
            )

            final_readback[
                operation_key
            ] = {
                "page_id":
                    page_id,
                "page":
                    page,
                "checks":
                    checks,
            }

            print(
                page_id,
                "PASS"
                if row_green
                else "FAIL",
                repr(
                    page.get(
                        "title"
                    )
                ),
            )

        evidence[
            "final_readback"
        ] = final_readback
        evidence[
            "checks"
        ][
            "all_four_real_pages_readback_green"
        ] = readback_green

        if not readback_green:
            raise RuntimeError(
                "At least one final real page failed independent readback"
            )

        update_journal(
            journal,
            "ALL_FOUR_REAL_PAGES_READBACK_GREEN",
            final_page_ids=sorted(
                {
                    str(
                        row[
                            "page_id"
                        ]
                    )
                    for row
                    in final_readback.values()
                }
            ),
        )

        print()
        print(
            "7. FINAL REAL-STATE RESTART — ZERO REPLAY"
        )
        print("-" * 120)

        restart_delegate = (
            NeverDelegate()
        )

        restart_cp = (
            control_cls(
                client=restart_delegate,
                state_path=C4F_STATE,
                max_pages=0,
                max_retries=2,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )
        )

        restart_bypass = (
            BypassSentinel()
        )

        before_restart_bytes = (
            C4F_STATE.read_bytes()
        )

        restart_result = (
            publish_regulation(
                reg_id=REG_ID,
                json_chunked_path=C4F_SUBSET,
                client=restart_bypass,
                root_page_id=PILOT_PAGE_ID,
                control_plane=restart_cp,
            )
        )

        after_restart_bytes = (
            C4F_STATE.read_bytes()
        )

        restart_checks = {
            "restart_result_exact":
                restart_result
                == publish_result,
            "restart_delegate_zero":
                restart_delegate.calls
                == [],
            "restart_bypass_zero":
                restart_bypass.calls
                == [],
            "restart_state_byte_identical":
                after_restart_bytes
                == before_restart_bytes,
        }

        for (
            name,
            passed,
        ) in restart_checks.items():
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
                "Final real-state zero-replay restart failed"
            )

        update_journal(
            journal,
            "FINAL_ZERO_REPLAY_RESTART_GREEN",
            restart_result=restart_result,
            final_state_sha256=sha256(
                after_restart_bytes
            ).hexdigest(),
        )

        evidence[
            "final_restart"
        ] = {
            "result":
                restart_result,
            "checks":
                restart_checks,
        }

        print()
        print(
            "8. FINAL MUTATION BOUNDS / ARTIFACT SEAL"
        )
        print("-" * 120)

        successful_puts = [
            row
            for row
            in network_rows
            if (
                row.get(
                    "method"
                )
                == "PUT"
                and row.get(
                    "status_code"
                )
                is not None
                and 200
                <= int(
                    row[
                        "status_code"
                    ]
                )
                < 300
            )
        ]

        successful_posts = [
            row
            for row
            in network_rows
            if (
                row.get(
                    "method"
                )
                == "POST"
                and row.get(
                    "status_code"
                )
                is not None
                and 200
                <= int(
                    row[
                        "status_code"
                    ]
                )
                < 300
            )
        ]

        forbidden_attempts = [
            row
            for row
            in mutation_rows
            if row.get(
                "blocked"
            )
            is True
        ]

        final_artifact_checks = {
            "exact_two_successful_puts":
                len(
                    successful_puts
                )
                == 2,
            "exact_two_successful_posts":
                len(
                    successful_posts
                )
                == 2,
            "zero_forbidden_method_attempts":
                forbidden_attempts
                == [],
            "production_byte_identical":
                PRODUCTION.read_bytes()
                == production_before,
            "production_sha_exact":
                digest(
                    PRODUCTION
                )
                == EXPECTED_HASHES[
                    "modules/confluencer.py"
                ],
            "production_backup_byte_identical":
                PRODUCTION_BACKUP.read_bytes()
                == production_backup_before,
            "stage4_seal_byte_identical":
                STAGE4_SUMS.read_bytes()
                == stage4_before,
            "original_state_backup_exact":
                digest(
                    C4F_STATE_BACKUP
                )
                == EXPECTED_HASHES[
                    "tests_manual/test_p1_07c4f/real_publication_state.json"
                ],
            "final_state_four_success":
                all(
                    row.get(
                        "status"
                    )
                    == "SUCCESS"
                    for row
                    in (
                        load_json(
                            C4F_STATE
                        ).get(
                            "operations"
                        )
                        or {}
                    ).values()
                ),
        }

        for (
            name,
            passed,
        ) in final_artifact_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        evidence[
            "checks"
        ][
            "mutation_bounds_and_artifact_seal_green"
        ] = all(
            final_artifact_checks.values()
        )

        evidence[
            "final_artifact_checks"
        ] = final_artifact_checks

        if not all(
            final_artifact_checks.values()
        ):
            raise RuntimeError(
                "Final mutation-bound/artifact seal failed"
            )

        evidence[
            "status"
        ] = "GREEN"
        evidence[
            "classification"
        ] = (
            "GUARDED_REAL_PARTIAL_C4F_RECOVERY_GREEN"
        )
        evidence[
            "decision"
        ] = (
            "The historical partial C4F run is now recovered: both existing "
            "structural pages were version-safely renamed, only the two "
            "root-cause-fixed Article operations were explicitly re-armed and "
            "created, all four real pages pass readback, and final restart "
            "performs zero delegate replay. Preserve the original state backup, "
            "D9 journal, and immutable D9 evidence."
        )

        update_journal(
            journal,
            "D9_GREEN_COMPLETE",
            final_state_sha256=digest(
                C4F_STATE
            ),
            classification=evidence[
                "classification"
            ],
        )

        print()
        print(
            "classification:",
            evidence[
                "classification"
            ],
        )

    except Exception as exc:
        evidence[
            "status"
        ] = "RED"
        evidence[
            "classification"
        ] = (
            "GUARDED_REAL_PARTIAL_C4F_RECOVERY_RED"
        )
        evidence[
            "error"
        ] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D9 RED:",
            evidence[
                "error"
            ],
        )
        print(
            "NO DELETE / NO ROLLBACK / NO SILENT RESET."
        )
        print(
            "Preserve current real pages, current checkpoint, state backup, journal, and evidence."
        )

        if JOURNAL.exists():
            try:
                journal = load_json(
                    JOURNAL
                )

                update_journal(
                    journal,
                    "D9_RED_PRESERVED",
                    error=evidence[
                        "error"
                    ],
                    current_real_state_sha256=(
                        digest(
                            C4F_STATE
                        )
                        if C4F_STATE.is_file()
                        else None
                    ),
                )
            except Exception:
                pass

    finally:
        requests.sessions.Session.request = (
            original_request
        )

        evidence[
            "network_requests"
        ] = network_rows
        evidence[
            "network_write_attempts"
        ] = mutation_rows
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
            "stage4_sums_sha256_final"
        ] = (
            digest(
                STAGE4_SUMS
            )
            if STAGE4_SUMS.is_file()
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
            "c4f_state_backup_sha256"
        ] = (
            digest(
                C4F_STATE_BACKUP
            )
            if C4F_STATE_BACKUP.is_file()
            else None
        )
        evidence[
            "journal_sha256_final"
        ] = (
            digest(
                JOURNAL
            )
            if JOURNAL.is_file()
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
        ] = now_utc()

        RUNS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        evidence_path = (
            RUNS_DIR
            / (
                run_id
                + "_guarded_real_partial_c4f_recovery.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite immutable D9 run evidence"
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
            "Journal:",
            (
                str(
                    JOURNAL.relative_to(
                        ROOT
                    )
                )
                if JOURNAL.exists()
                else None
            ),
        )
        print(
            "Journal SHA256:",
            (
                digest(
                    JOURNAL
                )
                if JOURNAL.exists()
                else None
            ),
        )
        print(
            "Original state backup SHA256:",
            evidence[
                "c4f_state_backup_sha256"
            ],
        )
        print(
            "Current C4F state SHA256:",
            evidence[
                "c4f_state_sha256_final"
            ],
        )
        print(
            "Production SHA256:",
            evidence[
                "production_sha256_final"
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
