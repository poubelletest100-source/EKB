"""
P1-07C4F — BOUNDED REAL CONFLUENCE BATCH CERTIFICATION

Purpose
-------
Certify the locally GREEN PublicationControlPlane against the real Confluence
Cloud target using a deliberately tiny, isolated AIFMD 069A batch.

Real side effects
-----------------
This harness MAY create/update at most FOUR logical publication operations
beneath the already-certified pilot container page:

    2981890  EKB_RPC_PILOT_AIFMD_069A

The four expected logical operations are:
1. regulation page
2. chapter page
3. Article 69a
4. Article 69-a

There is NO DELETE / rollback path in this harness.

The control plane is configured with:
    max_pages = 4
    max_retries = 2

A successful run performs:
- exact frozen local/evidence gates;
- target/environment gates;
- read-only verification of root and pilot container;
- local deterministic publication-surface planning;
- bounded real publish with persistent checkpoint;
- independent REST v2 read-back of all four page IDs;
- semantic body comparison against the local planned bodies;
- a second publish_regulation pass with THE SAME state and max_pages=0;
- proof of zero delegate replay on the second pass;
- proof that page versions and checkpoint state do not change on restart.

Resume policy
-------------
Fresh certification:
    state file must NOT already exist.

If a real run partially fails:
    preserve the state and evidence;
    rerun only with:
        EKB_C4F_RESUME=1

A fresh run aborts if the regulation page title already exists directly under
the pilot container, preventing an accidental update of an unrelated prior
page.

Security
--------
This script NEVER prints or stores EKB_CONFLUENCE_PASSWORD.

Before any real write it requires both:
    EKB_C4F_REAL_WRITE_ACK=YES
    EKB_C4F_TOKEN_ROTATED=YES

The latter is an explicit operator assertion that the previously exposed token
has been revoked/replaced.

Evidence
--------
Each invocation writes a UNIQUE immutable evidence JSON under:
    tests_manual/test_p1_07c4f/runs/

The persistent checkpoint is:
    tests_manual/test_p1_07c4f/real_publication_state.json

No failed evidence is overwritten by a later resume.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
import importlib
import inspect
import json
import os
from pathlib import Path
import re
import sys
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"

C4E_V4_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4e_v4_final_distinct_local_control_plane_certification.py"
)

C4E_V4_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4e_v4"
    / "final_distinct_local_control_plane_certification.json"
)

C4D2_V3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4d2_v3"
    / "guarded_return_contract_patch_evidence.json"
)

C3B2_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c3b2_v2"
    / "reconciled_independent_real_post_write_green.json"
)

STAGE4_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

AIFMD_STAGE4 = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "stage4_worktree"
    / "02011L0061-20260416"
    / "json"
    / "02011L0061-20260416_chunked.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
)

RUNS_DIR = OUTPUT_DIR / "runs"

STATE_PATH = (
    OUTPUT_DIR
    / "real_publication_state.json"
)

SUBSET_PATH = (
    OUTPUT_DIR
    / "aifmd_069A_subset_chunked.json"
)

EXPECTED_PRODUCTION_SHA256 = (
    "b055aaf523c34947aa4346800e70e215a4211ec15898babb4c60170496ed1ac7"
)

EXPECTED_AIFMD_SHA256 = (
    "18df87e35a88df1f1554f3df2e91084845cb77da9ea581f2ccc84f08831b5490"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        EXPECTED_PRODUCTION_SHA256,
    "modules/chunking.py":
        "c5818451e895b57907bcb0d1e5264c58fa2b1e196b193b1cf88f20ed76ce8917",
    "tests_manual/test_p1_07c4e_v4_final_distinct_local_control_plane_certification.py":
        "4ecb72e366dea0dc532247c820c9c6aa842646980485fed306fe7010ca8f7bcb",
    "tests_manual/test_p1_07c4e_v4/final_distinct_local_control_plane_certification.json":
        "254617d089c0561759f70d0eb609bdecce0d00aac9449100b723d0bba1b6c2c8",
    "tests_manual/test_p1_07c4d2_v3/guarded_return_contract_patch_evidence.json":
        "2addfc56f209af7611ae16f183d973fc531aabac6cee64de94f27a762ee9fbd7",
    "tests_manual/test_p1_07c3b2_v2/reconciled_independent_real_post_write_green.json":
        "37d89b6e35cc5a88b9c1866fdb984dc53671a8543400dd43731a7292599d95b9",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"
TARGET_ROOT_TITLE = "ekb_space"
TARGET_ROOT_PAGE_ID = "65825"
PILOT_CONTAINER_TITLE = "EKB_RPC_PILOT_AIFMD_069A"
PILOT_CONTAINER_PAGE_ID = "2981890"

MAX_PAGES = 4
MAX_RETRIES = 2

EXPECTED_ARTICLES = [
    {
        "title":
            "Article 69a : Assessment of the passport regime",
        "metadata_id":
            "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
            "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69a > 069A",
        "chunk_indexes":
            [0],
    },
    {
        "title":
            "Article 69-a : Other review",
        "metadata_id":
            "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
            "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69-a > 069A",
        "chunk_indexes":
            [0, 1, 2, 3],
    },
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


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


def state_payload() -> dict[str, Any] | None:
    if not STATE_PATH.exists():
        return None
    return load_json(STATE_PATH)


def state_hash() -> str | None:
    if not STATE_PATH.exists():
        return None
    return digest(STATE_PATH)


def redact_url(url: str) -> str:
    parsed = urlparse(str(url))
    if not parsed.scheme or not parsed.netloc:
        return str(url).split("?", 1)[0]
    return (
        parsed.scheme
        + "://"
        + parsed.netloc
        + parsed.path
    )


class VisibleTextParser(HTMLParser):
    def __init__(self):
        super().__init__(
            convert_charrefs=True
        )
        self.parts: list[str] = []

    def handle_data(self, data: str):
        self.parts.append(data)


def visible_text(value: str) -> str:
    parser = VisibleTextParser()
    parser.feed(
        unescape(
            str(value or "")
        )
    )
    parser.close()
    return re.sub(
        r"\s+",
        " ",
        " ".join(parser.parts),
    ).strip()


def body_storage_value(payload: dict[str, Any]) -> str:
    body = payload.get("body") or {}
    storage = body.get("storage")

    if isinstance(storage, dict):
        value = storage.get("value")
        if value is not None:
            return str(value)

    if isinstance(storage, str):
        return storage

    return ""


def load_and_gate_c4e_v4() -> dict[str, Any]:
    payload = load_json(
        C4E_V4_EVIDENCE
    )
    checks = payload.get("checks") or {}

    green = (
        digest(C4E_V4_HARNESS)
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4e_v4_final_distinct_local_control_plane_certification.py"
        ]
        and digest(C4E_V4_EVIDENCE)
        == EXPECTED_HASHES[
            "tests_manual/test_p1_07c4e_v4/final_distinct_local_control_plane_certification.json"
        ]
        and payload.get("phase")
        == "P1-07C4E-V4"
        and payload.get("status")
        == "GREEN"
        and payload.get("classification")
        == "FINAL_DISTINCT_LOCAL_CONTROL_PLANE_CERTIFICATION_GREEN_V4"
        and bool(checks)
        and all(
            value is True
            for value in checks.values()
        )
        and payload.get("network_attempts")
        == []
        and payload.get("real_confluence_mutation_invoked")
        is False
        and payload.get("production_code_modified")
        is False
        and payload.get("stage4_invoked")
        is False
    )

    return {
        "green":
            green,
        "sha256":
            digest(
                C4E_V4_EVIDENCE
            ),
        "classification":
            payload.get(
                "classification"
            ),
    }


def sealed_aifmd_subset() -> tuple[
    list[dict[str, Any]],
    dict[str, Any],
]:
    if digest(AIFMD_STAGE4) != EXPECTED_AIFMD_SHA256:
        raise AssertionError(
            "Sealed AIFMD Stage4 hash changed"
        )

    chunks = load_json(AIFMD_STAGE4)

    if not isinstance(chunks, list):
        raise AssertionError(
            "AIFMD Stage4 JSON is not a list"
        )

    expected_ids = {
        item["metadata_id"]
        for item in EXPECTED_ARTICLES
    }

    selected = [
        chunk
        for chunk in chunks
        if str(
            (chunk.get("metadata") or {})
            .get("id", "")
            or ""
        )
        in expected_ids
    ]

    observed = []

    for expected in EXPECTED_ARTICLES:
        rows = [
            chunk
            for chunk in selected
            if str(
                (chunk.get("metadata") or {})
                .get("id", "")
                or ""
            )
            == expected["metadata_id"]
        ]

        rows.sort(
            key=lambda chunk: int(
                (chunk.get("metadata") or {})
                .get("chunk_index", 0)
            )
        )

        indexes = [
            int(
                (chunk.get("metadata") or {})
                .get("chunk_index", 0)
            )
            for chunk in rows
        ]

        titles = {
            str(
                (chunk.get("metadata") or {})
                .get("Article_Title", "")
                or ""
            )
            for chunk in rows
        }

        if (
            indexes != expected["chunk_indexes"]
            or titles != {expected["title"]}
        ):
            raise AssertionError(
                "Sealed AIFMD oracle changed"
            )

        observed.append(
            {
                "metadata_id":
                    expected["metadata_id"],
                "title":
                    expected["title"],
                "chunk_indexes":
                    indexes,
            }
        )

    if len(selected) != 5:
        raise AssertionError(
            f"Expected 5 selected chunks, got {len(selected)}"
        )

    return selected, {
        "full_chunk_count":
            len(chunks),
        "selected_chunk_count":
            len(selected),
        "observed":
            observed,
    }


class PlanningTupleClient:
    def __init__(self):
        self.calls: list[dict[str, Any]] = []
        self.counter = 0

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        result = (
            f"planned-page-{self.counter}",
            "created",
        )
        self.calls.append(
            {
                "title":
                    str(title),
                "body":
                    str(body),
                "parent_id":
                    str(parent_id),
                "returned":
                    result,
            }
        )
        return result


class CountingDelegate:
    def __init__(self, client):
        self.client = client
        self.calls: list[dict[str, Any]] = []

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        row = {
            "title":
                str(title),
            "parent_id":
                str(parent_id),
            "body_sha256":
                sha256(
                    str(body).encode(
                        "utf-8"
                    )
                ).hexdigest(),
        }

        try:
            result = (
                self.client.create_or_update_page(
                    title,
                    body,
                    parent_id,
                )
            )
        except Exception as exc:
            row["error"] = (
                f"{type(exc).__name__}: {exc}"
            )
            self.calls.append(row)
            raise

        row["result"] = result
        self.calls.append(row)
        return result


class BypassSentinelClient:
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
                    [str(x) for x in args],
                "kwargs":
                    {
                        str(k): str(v)
                        for k, v in kwargs.items()
                    },
            }
        )
        raise AssertionError(
            "publish_regulation bypassed PublicationControlPlane"
        )


def instantiate_real_client(
    client_cls,
    env: dict[str, str],
):
    sig = inspect.signature(
        client_cls.__init__
    )

    known = {
        "base_url":
            env["url"],
        "url":
            env["url"],
        "confluence_url":
            env["url"],
        "space_key":
            env["space_key"],
        "space":
            env["space_key"],
        "username":
            env["user"],
        "user":
            env["user"],
        "email":
            env["user"],
        "password":
            env["password"],
        "token":
            env["password"],
        "api_token":
            env["password"],
    }

    kwargs = {}

    for name, param in sig.parameters.items():
        if name == "self":
            continue

        if name in known:
            kwargs[name] = known[name]
            continue

        if (
            param.default
            is inspect.Parameter.empty
            and param.kind
            not in {
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD,
            }
        ):
            raise RuntimeError(
                "Cannot safely instantiate ConfluenceClient; "
                f"unsupported required constructor parameter: {name!r}"
            )

    return client_cls(**kwargs), {
        "signature":
            list(sig.parameters),
        "provided_parameter_names":
            sorted(kwargs),
    }


def write_unique_evidence(
    run_id: str,
    payload: dict[str, Any],
) -> Path:
    RUNS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    path = (
        RUNS_DIR
        / (
            run_id
            + "_bounded_real_confluence_batch_certification.json"
        )
    )

    if path.exists():
        raise RuntimeError(
            f"Evidence path already exists: {path}"
        )

    path.write_bytes(
        canonical_json_bytes(
            payload
        )
    )

    return path


def main() -> int:
    run_id = datetime.now(
        timezone.utc
    ).strftime(
        "%Y%m%dT%H%M%S.%fZ"
    )

    started_at = datetime.now(
        timezone.utc
    ).isoformat()

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    evidence: dict[str, Any] = {
        "phase":
            "P1-07C4F",
        "run_id":
            run_id,
        "started_at_utc":
            started_at,
        "status":
            "RUNNING",
        "classification":
            None,
        "real_confluence_mutation_possible":
            True,
        "delete_or_rollback_supported":
            False,
        "target": {
            "url":
                TARGET_URL,
            "space_key":
                TARGET_SPACE_KEY,
            "space_id":
                TARGET_SPACE_ID,
            "root_page_id":
                TARGET_ROOT_PAGE_ID,
            "root_title":
                TARGET_ROOT_TITLE,
            "pilot_container_page_id":
                PILOT_CONTAINER_PAGE_ID,
            "pilot_container_title":
                PILOT_CONTAINER_TITLE,
        },
        "control_plane": {
            "max_pages":
                MAX_PAGES,
            "max_retries":
                MAX_RETRIES,
            "state_path":
                STATE_PATH.relative_to(
                    ROOT
                ).as_posix(),
        },
        "network_requests": [],
        "checks": {},
        "error": None,
    }

    network_rows: list[dict[str, Any]] = []
    real_write_phase_started = False
    original_request = None

    try:
        print("=" * 120)
        print(
            "P1-07C4F — BOUNDED REAL CONFLUENCE BATCH CERTIFICATION"
        )
        print("=" * 120)

        # ----------------------------------------------------------------------------------
        # 1. Frozen chain
        # ----------------------------------------------------------------------------------

        print()
        print(
            "1. FROZEN LOCAL GREEN / SOURCE GATES"
        )
        print("-" * 120)

        frozen_rows = {}
        frozen_green = True

        for relative, expected in EXPECTED_HASHES.items():
            path = ROOT / relative
            actual = (
                digest(path)
                if path.is_file()
                else None
            )
            passed = actual == expected
            frozen_green = (
                frozen_green and passed
            )
            frozen_rows[relative] = {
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

        c4e_gate = load_and_gate_c4e_v4()

        print(
            "C4E V4 local final GREEN gate:",
            c4e_gate,
        )

        evidence["frozen_hashes"] = (
            frozen_rows
        )
        evidence["c4e_v4_gate"] = (
            c4e_gate
        )
        evidence["checks"][
            "frozen_local_chain_green"
        ] = (
            frozen_green
            and c4e_gate["green"]
        )

        if not evidence["checks"][
            "frozen_local_chain_green"
        ]:
            raise RuntimeError(
                "Frozen local GREEN chain changed"
            )

        # ----------------------------------------------------------------------------------
        # 2. Environment / operator safety
        # ----------------------------------------------------------------------------------

        print()
        print(
            "2. TARGET / SECRET / OPERATOR SAFETY GATES"
        )
        print("-" * 120)

        env = {
            "enabled":
                os.environ.get(
                    "EKB_CONFLUENCE_ENABLED",
                    "",
                ).strip(),
            "url":
                os.environ.get(
                    "EKB_CONFLUENCE_URL",
                    "",
                ).strip().rstrip("/"),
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
            "root_title":
                os.environ.get(
                    "EKB_CONFLUENCE_ROOT_TITLE",
                    "",
                ).strip(),
            "password":
                os.environ.get(
                    "EKB_CONFLUENCE_PASSWORD",
                    "",
                ),
            "write_ack":
                os.environ.get(
                    "EKB_C4F_REAL_WRITE_ACK",
                    "",
                ).strip(),
            "token_rotated":
                os.environ.get(
                    "EKB_C4F_TOKEN_ROTATED",
                    "",
                ).strip(),
            "resume":
                os.environ.get(
                    "EKB_C4F_RESUME",
                    "",
                ).strip(),
        }

        env_checks = {
            "enabled":
                env["enabled"] == "1",
            "url_exact":
                env["url"] == TARGET_URL,
            "space_key_exact":
                env["space_key"]
                == TARGET_SPACE_KEY,
            "user_exact":
                env["user"]
                == TARGET_USER,
            "root_title_exact":
                env["root_title"]
                == TARGET_ROOT_TITLE,
            "api_token_present":
                bool(
                    env["password"]
                ),
            "real_write_ack":
                env["write_ack"]
                == "YES",
            "replacement_token_ack":
                env["token_rotated"]
                == "YES",
        }

        for name, passed in env_checks.items():
            print(
                f"{name}: "
                f"{'PASS' if passed else 'FAIL'}"
            )

        evidence["environment_checks"] = (
            env_checks
        )
        evidence["environment"] = {
            "enabled":
                env["enabled"],
            "url":
                env["url"],
            "space_key":
                env["space_key"],
            "user":
                env["user"],
            "root_title":
                env["root_title"],
            "api_token_present":
                bool(env["password"]),
            "api_token_value_recorded":
                False,
            "real_write_ack":
                env["write_ack"],
            "token_rotated_ack":
                env["token_rotated"],
            "resume":
                env["resume"],
        }

        if not all(env_checks.values()):
            raise RuntimeError(
                "Environment/operator safety gate failed"
            )

        state_preexists = (
            STATE_PATH.exists()
        )
        resume_requested = (
            env["resume"] == "1"
        )

        resume_gate = (
            (
                not state_preexists
                and not resume_requested
            )
            or (
                state_preexists
                and resume_requested
            )
        )

        evidence["state_before"] = {
            "exists":
                state_preexists,
            "sha256":
                state_hash(),
            "payload":
                state_payload(),
            "resume_requested":
                resume_requested,
        }

        evidence["checks"][
            "fresh_or_explicit_resume_gate"
        ] = resume_gate

        print(
            "state preexists:",
            state_preexists,
        )
        print(
            "resume requested:",
            resume_requested,
        )
        print(
            "fresh/resume gate:",
            "PASS" if resume_gate else "FAIL",
        )

        if not resume_gate:
            raise RuntimeError(
                "State/resume contract failed. Fresh run requires no state; "
                "existing state requires EKB_C4F_RESUME=1."
            )

        # ----------------------------------------------------------------------------------
        # 3. Sealed subset and local publication plan
        # ----------------------------------------------------------------------------------

        print()
        print(
            "3. SEALED AIFMD SUBSET / LOCAL PUBLICATION PLAN"
        )
        print("-" * 120)

        selected, source_oracle = (
            sealed_aifmd_subset()
        )

        subset_bytes = canonical_json_bytes(
            selected
        )
        subset_sha = sha256(
            subset_bytes
        ).hexdigest()

        if SUBSET_PATH.exists():
            if SUBSET_PATH.read_bytes() != subset_bytes:
                raise RuntimeError(
                    "Existing C4F subset artifact differs from sealed source"
                )
        else:
            SUBSET_PATH.write_bytes(
                subset_bytes
            )

        evidence["subset"] = {
            "path":
                SUBSET_PATH.relative_to(
                    ROOT
                ).as_posix(),
            "sha256":
                subset_sha,
            "source_oracle":
                source_oracle,
        }

        module = importlib.import_module(
            "modules.confluencer"
        )
        control_cls = getattr(
            module,
            "PublicationControlPlane",
        )
        publish_regulation = getattr(
            module,
            "publish_regulation",
        )
        client_cls = getattr(
            module,
            "ConfluenceClient",
        )

        planner = PlanningTupleClient()

        planned_result = publish_regulation(
            reg_id="AIFMD_069A_C4F",
            json_chunked_path=SUBSET_PATH,
            client=planner,
            root_page_id=PILOT_CONTAINER_PAGE_ID,
        )

        planned_titles = [
            row["title"]
            for row in planner.calls
        ]

        plan_green = (
            planned_result
            == {
                "created": 4,
                "updated": 0,
                "failed": 0,
            }
            and len(planner.calls)
            == MAX_PAGES
            and set(
                expected["title"]
                for expected in EXPECTED_ARTICLES
            ).issubset(
                set(planned_titles)
            )
        )

        evidence["local_plan"] = {
            "result":
                planned_result,
            "call_count":
                len(planner.calls),
            "calls": [
                {
                    "title":
                        row["title"],
                    "parent_id":
                        row["parent_id"],
                    "body_sha256":
                        sha256(
                            row["body"].encode(
                                "utf-8"
                            )
                        ).hexdigest(),
                    "visible_text_sha256":
                        sha256(
                            visible_text(
                                row["body"]
                            ).encode(
                                "utf-8"
                            )
                        ).hexdigest(),
                }
                for row in planner.calls
            ],
        }

        evidence["checks"][
            "local_plan_exact_four_operations"
        ] = plan_green

        print(
            "local planned result:",
            planned_result,
        )
        print(
            "local planned call count:",
            len(planner.calls),
        )
        print(
            "local plan:",
            "PASS" if plan_green else "FAIL",
        )

        if not plan_green:
            raise RuntimeError(
                "Local publication plan is not exactly four operations"
            )

        regulation_title = (
            planner.calls[0]["title"]
        )

        planned_body_by_title = {
            row["title"]:
                row["body"]
            for row in planner.calls
        }

        # ----------------------------------------------------------------------------------
        # 4. Install network audit and perform read-only target preflight
        # ----------------------------------------------------------------------------------

        print()
        print(
            "4. REAL CONFLUENCE READ-ONLY PREFLIGHT"
        )
        print("-" * 120)

        import requests

        original_request = (
            requests.sessions.Session.request
        )

        def audited_request(
            session,
            method,
            url,
            *args,
            **kwargs,
        ):
            row = {
                "method":
                    str(method).upper(),
                "url":
                    redact_url(
                        str(url)
                    ),
                "real_write_phase_started":
                    real_write_phase_started,
            }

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

            row["status_code"] = (
                response.status_code
            )
            network_rows.append(row)
            return response

        requests.sessions.Session.request = (
            audited_request
        )

        read_session = requests.Session()
        read_session.auth = (
            env["user"],
            env["password"],
        )
        read_session.headers.update(
            {
                "Accept":
                    "application/json",
            }
        )

        def get_page(page_id: str):
            response = read_session.get(
                (
                    env["url"]
                    + "/api/v2/pages/"
                    + str(page_id)
                ),
                params={
                    "body-format":
                        "storage",
                },
                timeout=30,
            )
            response.raise_for_status()
            return response.json()

        def find_exact_title(
            title: str,
        ):
            response = read_session.get(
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
                timeout=30,
            )
            response.raise_for_status()
            payload = response.json()
            return [
                row
                for row in (
                    payload.get("results")
                    or []
                )
                if str(
                    row.get("title", "")
                )
                == title
            ]

        root_page = get_page(
            TARGET_ROOT_PAGE_ID
        )
        pilot_page = get_page(
            PILOT_CONTAINER_PAGE_ID
        )

        root_checks = {
            "root_id":
                str(root_page.get("id"))
                == TARGET_ROOT_PAGE_ID,
            "root_title":
                str(root_page.get("title"))
                == TARGET_ROOT_TITLE,
            "root_space":
                str(root_page.get("spaceId"))
                == TARGET_SPACE_ID,
            "pilot_id":
                str(pilot_page.get("id"))
                == PILOT_CONTAINER_PAGE_ID,
            "pilot_title":
                str(pilot_page.get("title"))
                == PILOT_CONTAINER_TITLE,
            "pilot_space":
                str(pilot_page.get("spaceId"))
                == TARGET_SPACE_ID,
            "pilot_parent":
                str(pilot_page.get("parentId"))
                == TARGET_ROOT_PAGE_ID,
        }

        for name, passed in root_checks.items():
            print(
                f"{name}: "
                f"{'PASS' if passed else 'FAIL'}"
            )

        evidence["read_only_preflight"] = {
            "root_checks":
                root_checks,
            "root": {
                "id":
                    root_page.get("id"),
                "title":
                    root_page.get("title"),
                "spaceId":
                    root_page.get("spaceId"),
                "parentId":
                    root_page.get("parentId"),
            },
            "pilot": {
                "id":
                    pilot_page.get("id"),
                "title":
                    pilot_page.get("title"),
                "spaceId":
                    pilot_page.get("spaceId"),
                "parentId":
                    pilot_page.get("parentId"),
            },
        }

        if not all(root_checks.values()):
            raise RuntimeError(
                "Real Confluence root/pilot preflight failed"
            )

        if not state_preexists:
            title_matches = find_exact_title(
                regulation_title
            )
            conflicting = [
                row
                for row in title_matches
                if str(
                    row.get("parentId")
                )
                == PILOT_CONTAINER_PAGE_ID
            ]

            evidence[
                "read_only_preflight"
            ][
                "fresh_regulation_title_matches"
            ] = [
                {
                    "id":
                        row.get("id"),
                    "title":
                        row.get("title"),
                    "parentId":
                        row.get("parentId"),
                }
                for row in conflicting
            ]

            no_conflict = (
                conflicting == []
            )

            evidence["checks"][
                "fresh_run_no_existing_regulation_under_pilot"
            ] = no_conflict

            print(
                "fresh regulation-title conflict:",
                "NONE" if no_conflict else conflicting,
            )

            if not no_conflict:
                raise RuntimeError(
                    "Fresh run aborted: regulation title already exists "
                    "directly under the pilot container"
                )
        else:
            evidence["checks"][
                "fresh_run_no_existing_regulation_under_pilot"
            ] = True

        # ----------------------------------------------------------------------------------
        # 5. Real bounded publication
        # ----------------------------------------------------------------------------------

        print()
        print(
            "5. REAL BOUNDED PUBLICATION — MAX 4 LOGICAL OPERATIONS"
        )
        print("-" * 120)

        real_client, constructor_info = (
            instantiate_real_client(
                client_cls,
                env,
            )
        )

        first_delegate = CountingDelegate(
            real_client
        )
        bypass = BypassSentinelClient()

        cp = control_cls(
            client=first_delegate,
            state_path=STATE_PATH,
            max_pages=MAX_PAGES,
            max_retries=MAX_RETRIES,
            dry_run=False,
        )

        state_sha_before_publish = (
            state_hash()
        )

        real_write_phase_started = True

        first_result = publish_regulation(
            reg_id="AIFMD_069A_C4F",
            json_chunked_path=SUBSET_PATH,
            client=bypass,
            root_page_id=PILOT_CONTAINER_PAGE_ID,
            control_plane=cp,
        )

        real_write_phase_started = False

        first_state = state_payload()
        first_state_sha = state_hash()

        if not isinstance(first_state, dict):
            raise RuntimeError(
                "Publication state missing after real publish"
            )

        operations = (
            first_state.get("operations")
            or {}
        )

        success_rows = {
            key: row
            for key, row in operations.items()
            if isinstance(row, dict)
            and row.get("status")
            == "SUCCESS"
        }

        all_four_success = (
            len(operations) == 4
            and len(success_rows) == 4
            and first_result.get("failed")
            == 0
            and (
                first_result.get("created", 0)
                + first_result.get("updated", 0)
            )
            == 4
            and bypass.calls == []
        )

        evidence["real_publish"] = {
            "constructor":
                constructor_info,
            "result":
                first_result,
            "delegate_call_count":
                len(first_delegate.calls),
            "delegate_calls":
                first_delegate.calls,
            "bypass_calls":
                bypass.calls,
            "state_sha256_before":
                state_sha_before_publish,
            "state_sha256_after":
                first_state_sha,
            "state":
                first_state,
        }

        evidence["checks"][
            "real_publish_four_success_operations"
        ] = all_four_success

        print(
            "real publish result:",
            first_result,
        )
        print(
            "real delegate calls this invocation:",
            len(first_delegate.calls),
        )
        print(
            "four SUCCESS operations:",
            "PASS" if all_four_success else "FAIL",
        )

        if not all_four_success:
            raise RuntimeError(
                "Real bounded publication did not finish with exactly "
                "four SUCCESS logical operations"
            )

        # ----------------------------------------------------------------------------------
        # 6. Independent read-back
        # ----------------------------------------------------------------------------------

        print()
        print(
            "6. INDEPENDENT REST V2 READ-BACK OF ALL SUCCESS PAGES"
        )
        print("-" * 120)

        readbacks = {}
        readback_green = True
        versions_before_restart = {}

        for operation_key, row in success_rows.items():
            page_id = str(
                row.get("page_id")
            )
            title = str(
                row.get("title")
            )
            parent_id = str(
                row.get("parent_id")
            )

            remote = get_page(
                page_id
            )

            storage = body_storage_value(
                remote
            )

            planned_body = (
                planned_body_by_title.get(
                    title
                )
            )

            title_known = (
                planned_body is not None
            )

            semantic_body_exact = (
                title_known
                and visible_text(storage)
                == visible_text(
                    planned_body
                )
            )

            source_metadata_visible = True

            if operation_key.startswith(
                "source:"
            ):
                metadata_id = (
                    operation_key[
                        len("source:"):
                    ]
                )
                source_metadata_visible = (
                    metadata_id
                    in unescape(storage)
                )

            version = (
                remote.get("version")
                or {}
            ).get("number")

            versions_before_restart[
                page_id
            ] = version

            checks = {
                "id_exact":
                    str(remote.get("id"))
                    == page_id,
                "title_exact":
                    str(remote.get("title"))
                    == title,
                "space_exact":
                    str(remote.get("spaceId"))
                    == TARGET_SPACE_ID,
                "parent_exact":
                    str(remote.get("parentId"))
                    == parent_id,
                "body_storage_present":
                    bool(storage),
                "planned_title_known":
                    title_known,
                "semantic_visible_text_exact":
                    semantic_body_exact,
                "source_metadata_id_visible":
                    source_metadata_visible,
                "version_present":
                    isinstance(version, int),
            }

            row_green = all(
                checks.values()
            )
            readback_green = (
                readback_green
                and row_green
            )

            readbacks[
                operation_key
            ] = {
                "page_id":
                    page_id,
                "checks":
                    checks,
                "version":
                    version,
                "remote_title":
                    remote.get("title"),
                "remote_parent_id":
                    remote.get("parentId"),
                "remote_space_id":
                    remote.get("spaceId"),
                "storage_sha256":
                    sha256(
                        storage.encode(
                            "utf-8"
                        )
                    ).hexdigest(),
                "storage_visible_text_sha256":
                    sha256(
                        visible_text(
                            storage
                        ).encode(
                            "utf-8"
                        )
                    ).hexdigest(),
                "planned_visible_text_sha256":
                    (
                        sha256(
                            visible_text(
                                planned_body
                            ).encode(
                                "utf-8"
                            )
                        ).hexdigest()
                        if planned_body
                        is not None
                        else None
                    ),
            }

            print(
                operation_key,
                "->",
                page_id,
                "PASS" if row_green else "FAIL",
            )

        evidence["readback_before_restart"] = (
            readbacks
        )
        evidence["checks"][
            "all_four_pages_independent_readback_green"
        ] = readback_green

        if not readback_green:
            raise RuntimeError(
                "Independent real Confluence read-back failed"
            )

        # ----------------------------------------------------------------------------------
        # 7. Same-state restart with max_pages=0
        # ----------------------------------------------------------------------------------

        print()
        print(
            "7. SAME-STATE RESTART — EXPECT ZERO DELEGATE REPLAY"
        )
        print("-" * 120)

        state_bytes_before_restart = (
            STATE_PATH.read_bytes()
        )
        state_sha_before_restart = (
            sha256(
                state_bytes_before_restart
            ).hexdigest()
        )

        restart_delegate = CountingDelegate(
            real_client
        )
        restart_bypass = (
            BypassSentinelClient()
        )

        restart_cp = control_cls(
            client=restart_delegate,
            state_path=STATE_PATH,
            max_pages=0,
            max_retries=MAX_RETRIES,
            dry_run=False,
        )

        real_write_phase_started = True

        restart_result = publish_regulation(
            reg_id="AIFMD_069A_C4F",
            json_chunked_path=SUBSET_PATH,
            client=restart_bypass,
            root_page_id=PILOT_CONTAINER_PAGE_ID,
            control_plane=restart_cp,
        )

        real_write_phase_started = False

        state_bytes_after_restart = (
            STATE_PATH.read_bytes()
        )

        state_sha_after_restart = (
            sha256(
                state_bytes_after_restart
            ).hexdigest()
        )

        restart_zero_replay = (
            restart_delegate.calls
            == []
            and restart_bypass.calls
            == []
            and restart_result
            == first_result
            and state_bytes_after_restart
            == state_bytes_before_restart
        )

        print(
            "restart result:",
            restart_result,
        )
        print(
            "restart delegate calls:",
            len(restart_delegate.calls),
        )
        print(
            "restart state unchanged:",
            state_bytes_after_restart
            == state_bytes_before_restart,
        )
        print(
            "zero replay:",
            "PASS" if restart_zero_replay else "FAIL",
        )

        evidence["restart"] = {
            "result":
                restart_result,
            "delegate_calls":
                restart_delegate.calls,
            "bypass_calls":
                restart_bypass.calls,
            "state_sha256_before":
                state_sha_before_restart,
            "state_sha256_after":
                state_sha_after_restart,
            "state_byte_identical":
                state_bytes_after_restart
                == state_bytes_before_restart,
        }
        evidence["checks"][
            "restart_zero_delegate_replay_and_identical_result"
        ] = restart_zero_replay

        if not restart_zero_replay:
            raise RuntimeError(
                "Same-state restart replayed a delegate write or changed state"
            )

        # ----------------------------------------------------------------------------------
        # 8. Read-back versions after restart
        # ----------------------------------------------------------------------------------

        print()
        print(
            "8. POST-RESTART VERSION READ-BACK"
        )
        print("-" * 120)

        versions_after_restart = {}
        version_green = True

        for operation_key, row in success_rows.items():
            page_id = str(
                row.get("page_id")
            )
            remote = get_page(
                page_id
            )
            version = (
                remote.get("version")
                or {}
            ).get("number")

            versions_after_restart[
                page_id
            ] = version

            same = (
                version
                == versions_before_restart[
                    page_id
                ]
            )

            version_green = (
                version_green
                and same
            )

            print(
                page_id,
                "version before=",
                versions_before_restart[
                    page_id
                ],
                "after=",
                version,
                "PASS" if same else "FAIL",
            )

        evidence[
            "versions_before_restart"
        ] = versions_before_restart
        evidence[
            "versions_after_restart"
        ] = versions_after_restart
        evidence["checks"][
            "restart_did_not_increment_any_page_version"
        ] = version_green

        if not version_green:
            raise RuntimeError(
                "At least one page version changed during checkpoint restart"
            )

        # ----------------------------------------------------------------------------------
        # 9. Network-method and immutable local seals
        # ----------------------------------------------------------------------------------

        print()
        print(
            "9. NETWORK METHOD / LOCAL IMMUTABILITY SEAL"
        )
        print("-" * 120)

        methods = [
            row["method"]
            for row in network_rows
        ]

        forbidden_methods = [
            row
            for row in network_rows
            if row["method"]
            in {
                "DELETE",
                "PATCH",
            }
        ]

        real_write_http_attempts = [
            row
            for row in network_rows
            if row["method"]
            in {
                "POST",
                "PUT",
            }
            and row.get(
                "real_write_phase_started"
            )
        ]

        write_attempt_bound = (
            len(
                real_write_http_attempts
            )
            <= (
                MAX_PAGES
                * (
                    1
                    + MAX_RETRIES
                )
            )
        )

        post_local_hashes = {
            relative:
                digest(
                    ROOT / relative
                )
            for relative
            in EXPECTED_HASHES
        }

        local_immutable = all(
            post_local_hashes[
                relative
            ]
            == expected
            for relative, expected
            in EXPECTED_HASHES.items()
        )

        aifmd_immutable = (
            digest(AIFMD_STAGE4)
            == EXPECTED_AIFMD_SHA256
        )

        evidence["network_requests"] = (
            network_rows
        )
        evidence["network_summary"] = {
            "request_count":
                len(network_rows),
            "methods":
                methods,
            "forbidden_delete_patch":
                forbidden_methods,
            "real_write_http_attempt_count":
                len(
                    real_write_http_attempts
                ),
            "max_allowed_write_http_attempts":
                MAX_PAGES
                * (
                    1
                    + MAX_RETRIES
                ),
        }

        evidence["post_local_hashes"] = (
            post_local_hashes
        )

        evidence["checks"][
            "no_delete_or_patch_http_method"
        ] = (
            forbidden_methods == []
        )
        evidence["checks"][
            "real_write_http_attempts_within_retry_bound"
        ] = write_attempt_bound
        evidence["checks"][
            "local_frozen_files_unchanged"
        ] = local_immutable
        evidence["checks"][
            "sealed_aifmd_stage4_unchanged"
        ] = aifmd_immutable

        for name in [
            "no_delete_or_patch_http_method",
            "real_write_http_attempts_within_retry_bound",
            "local_frozen_files_unchanged",
            "sealed_aifmd_stage4_unchanged",
        ]:
            print(
                name,
                "PASS"
                if evidence["checks"][name]
                else "FAIL",
            )

        # ----------------------------------------------------------------------------------
        # 10. Final classification
        # ----------------------------------------------------------------------------------

        all_green = all(
            value is True
            for value
            in evidence["checks"].values()
        )

        if not all_green:
            raise RuntimeError(
                "One or more final C4F checks are RED"
            )

        evidence["status"] = "GREEN"
        evidence["classification"] = (
            "BOUNDED_REAL_CONFLUENCE_BATCH_CERTIFICATION_GREEN"
        )

        print()
        print(
            "classification:",
            evidence["classification"],
        )

    except Exception as exc:
        real_write_phase_started = False
        evidence["status"] = "RED"
        evidence["classification"] = (
            "BOUNDED_REAL_CONFLUENCE_BATCH_CERTIFICATION_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )
        evidence["state_after_error"] = {
            "exists":
                STATE_PATH.exists(),
            "sha256":
                state_hash(),
            "payload":
                state_payload(),
        }
        evidence["network_requests"] = (
            network_rows
        )

        print()
        print(
            "P1-07C4F RED:",
            evidence["error"],
        )
        print(
            "State preserved:",
            STATE_PATH.exists(),
        )
        print(
            "NO DELETE / NO ROLLBACK / NO STATE RESET attempted."
        )

    finally:
        if original_request is not None:
            try:
                import requests
                requests.sessions.Session.request = (
                    original_request
                )
            except Exception:
                pass

        evidence["finished_at_utc"] = (
            datetime.now(
                timezone.utc
            ).isoformat()
        )
        evidence["final_state"] = {
            "exists":
                STATE_PATH.exists(),
            "sha256":
                state_hash(),
            "payload":
                state_payload(),
        }
        evidence["network_requests"] = (
            network_rows
        )
        evidence["secrets"] = {
            "api_token_recorded":
                False,
            "authorization_headers_recorded":
                False,
        }

        evidence_path = write_unique_evidence(
            run_id,
            evidence,
        )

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
            "Persistent state:",
            STATE_PATH.relative_to(
                ROOT
            ),
        )
        print(
            "Persistent state SHA256:",
            state_hash(),
        )

    if evidence["status"] == "GREEN":
        print(
            "P1-07C4F: GREEN — bounded real Confluence batch certified. "
            "Four logical publication operations are SUCCESS, all four real "
            "pages passed independent REST v2 read-back, the same checkpoint "
            "restart replayed zero delegate writes and changed no page "
            "versions, no DELETE/PATCH occurred, and the persistent manifest "
            "is preserved for the next rollout gate."
        )
        return 0

    print(
        "P1-07C4F: RED — preserve state and immutable run evidence. "
        "Do not delete pages, reset the checkpoint, or rerun as fresh. "
        "Diagnose first; if the state is partial, resume only with "
        "EKB_C4F_RESUME=1."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
