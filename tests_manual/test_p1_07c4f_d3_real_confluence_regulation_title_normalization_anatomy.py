"""
P1-07C4F-D3 — REAL CONFLUENCE REGULATION TITLE NORMALIZATION ANATOMY

Purpose
-------
Explain the only remaining D2 V2 structural read-back mismatch:

    regulation page_id = 3047427
    checkpoint status  = SUCCESS
    strict mismatch    = title_exact only

This diagnostic is:
- GET-only on the network;
- read-only for the persistent C4F checkpoint;
- read-only for production and Stage4 artifacts;
- local-only for publish_regulation planning.

Any non-GET HTTP method is blocked immediately.

It freezes the partial C4F chain and the D2 V2 collision proof, then compares:
1. deterministic locally planned regulation title;
2. title persisted in the C4F SUCCESS checkpoint row;
3. REST v1 title for page 3047427;
4. REST v2 title for page 3047427.

It reports:
- repr()
- Unicode/code-point length
- UTF-8 byte length
- newline / CR / tab counts
- NFC / NFKC forms
- first differing index
- surrounding code points
- whitespace-collapse equivalence
- newline-to-space equivalence
- prefix/truncation relationships

No page is created, updated, moved, or deleted.
"""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import sys
from typing import Any
from urllib.parse import urlparse
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d3"
)
RUNS_DIR = OUTPUT_DIR / "runs"

PRODUCTION = ROOT / "modules" / "confluencer.py"

C4F_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_bounded_real_confluence_batch_certification.py"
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

C4F_SUBSET = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "aifmd_069A_subset_chunked.json"
)

D2_V2_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d2_v2_real_confluence_space_wide_title_collision_anatomy.py"
)

D2_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d2"
    / "runs"
    / "20260817T011554.421654Z_space_wide_title_collision_anatomy_v2.json"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "b055aaf523c34947aa4346800e70e215a4211ec15898babb4c60170496ed1ac7",
    "tests_manual/test_p1_07c4f_bounded_real_confluence_batch_certification.py":
        "ef0240766c8cc60444c5e85c821bed1fc077ea14123ec48c813f159a1c9f3c41",
    "tests_manual/test_p1_07c4f/runs/20260817T011107.195279Z_bounded_real_confluence_batch_certification.json":
        "290bc86370afe428cd883089b1af50a05d4285fae5693633153994a98db844cf",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c4f_d2_v2_real_confluence_space_wide_title_collision_anatomy.py":
        "19058bf068ff1b0d540d19ee2a1bb6d033538d163a5dd9735b435adb281aebb5",
    "tests_manual/test_p1_07c4f_d2/runs/20260817T011554.421654Z_space_wide_title_collision_anatomy_v2.json":
        "330fc8be5e26969aa0510df1be4e508c433a102c10265ff3dc58559a41b157cd",
}

TARGET_URL = "https://poubelletest100.atlassian.net/wiki"
TARGET_SPACE_KEY = "ekbspace"
TARGET_SPACE_ID = "65718"
TARGET_USER = "poubelletest100@gmail.com"
PILOT_PAGE_ID = "2981890"

EXPECTED_REGULATION_PAGE_ID = "3047427"
EXPECTED_CHAPTER_PAGE_ID = "3080230"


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


def collapse_whitespace(value: str) -> str:
    return " ".join(str(value).split())


def newline_to_space(value: str) -> str:
    return (
        str(value)
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", " ")
    )


def title_profile(value: str) -> dict[str, Any]:
    value = str(value)
    return {
        "repr": repr(value),
        "length_codepoints": len(value),
        "length_utf8_bytes": len(
            value.encode("utf-8")
        ),
        "newline_count": value.count("\n"),
        "carriage_return_count": value.count("\r"),
        "tab_count": value.count("\t"),
        "leading_whitespace": (
            len(value) - len(value.lstrip())
        ),
        "trailing_whitespace": (
            len(value) - len(value.rstrip())
        ),
        "nfc_repr": repr(
            unicodedata.normalize("NFC", value)
        ),
        "nfkc_repr": repr(
            unicodedata.normalize("NFKC", value)
        ),
        "collapsed_whitespace_repr":
            repr(collapse_whitespace(value)),
        "newline_to_space_repr":
            repr(newline_to_space(value)),
        "sha256_utf8":
            sha256(
                value.encode("utf-8")
            ).hexdigest(),
    }


def first_difference(a: str, b: str) -> dict[str, Any]:
    a = str(a)
    b = str(b)
    limit = min(len(a), len(b))
    index = None

    for i in range(limit):
        if a[i] != b[i]:
            index = i
            break

    if index is None and len(a) != len(b):
        index = limit

    if index is None:
        return {
            "equal": True,
            "index": None,
        }

    def char_info(value: str, i: int):
        if i >= len(value):
            return None
        ch = value[i]
        return {
            "repr": repr(ch),
            "codepoint": f"U+{ord(ch):04X}",
            "name": unicodedata.name(
                ch,
                "<unnamed>",
            ),
        }

    start = max(0, index - 20)
    end_a = min(len(a), index + 21)
    end_b = min(len(b), index + 21)

    return {
        "equal": False,
        "index": index,
        "a_char": char_info(a, index),
        "b_char": char_info(b, index),
        "a_context_repr": repr(
            a[start:end_a]
        ),
        "b_context_repr": repr(
            b[start:end_b]
        ),
    }


def relationship(a: str, b: str) -> dict[str, Any]:
    a = str(a)
    b = str(b)

    return {
        "exact":
            a == b,
        "strip_equal":
            a.strip() == b.strip(),
        "nfc_equal":
            unicodedata.normalize("NFC", a)
            == unicodedata.normalize("NFC", b),
        "nfkc_equal":
            unicodedata.normalize("NFKC", a)
            == unicodedata.normalize("NFKC", b),
        "collapse_whitespace_equal":
            collapse_whitespace(a)
            == collapse_whitespace(b),
        "newline_to_space_equal":
            newline_to_space(a)
            == b,
        "newline_to_space_then_collapse_equal":
            collapse_whitespace(
                newline_to_space(a)
            )
            == collapse_whitespace(b),
        "b_is_prefix_of_a":
            a.startswith(b),
        "a_is_prefix_of_b":
            b.startswith(a),
        "same_length":
            len(a) == len(b),
        "first_difference":
            first_difference(a, b),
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
                "title": str(title),
                "body": str(body),
                "parent_id": str(parent_id),
                "returned": result,
            }
        )
        return result


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D3 — REAL CONFLUENCE REGULATION TITLE NORMALIZATION ANATOMY"
    )
    print("=" * 120)

    run_id = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S.%fZ")

    evidence: dict[str, Any] = {
        "phase": "P1-07C4F-D3",
        "run_id": run_id,
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "network_requests": [],
        "network_write_attempts": [],
        "error": None,
    }

    import requests

    original_request = (
        requests.sessions.Session.request
    )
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
                "NON-GET HTTP METHOD BLOCKED: "
                f"{method_upper} {clean_url(str(url))}"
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

        row["status_code"] = (
            response.status_code
        )
        network_rows.append(row)
        return response

    requests.sessions.Session.request = (
        audited_get_only
    )

    try:
        print()
        print("1. FROZEN C4F / D2 V2 CHAIN")
        print("-" * 120)

        frozen = {}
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

            frozen[relative] = {
                "expected": expected,
                "actual": actual,
                "pass": passed,
            }

            print(
                relative,
                "PASS" if passed else "FAIL",
            )

        evidence["frozen"] = frozen
        evidence["checks"][
            "frozen_c4f_d2_v2_chain"
        ] = frozen_green

        if not frozen_green:
            raise RuntimeError(
                "Frozen C4F/D2 V2 chain changed"
            )

        d2 = load_json(D2_V2_EVIDENCE)
        d2_gate = (
            d2.get("status")
            == "DIAGNOSTIC_COMPLETE"
            and d2.get("classification")
            == (
                "CONFLUENCE_SPACE_WIDE_ARTICLE_"
                "TITLE_COLLISION_CONFIRMED"
            )
            and d2.get("network_write_attempts")
            == []
            and d2.get(
                "real_confluence_write_invoked"
            )
            is False
            and d2.get("production_modified")
            is False
            and d2.get("state_sha256_final")
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c4f/real_publication_state.json"
            ]
        )

        evidence["checks"][
            "d2_v2_collision_proof_green"
        ] = d2_gate

        print(
            "D2 V2 collision proof:",
            "PASS" if d2_gate else "FAIL",
        )

        if not d2_gate:
            raise RuntimeError(
                "D2 V2 collision evidence gate failed"
            )

        state_before = C4F_STATE.read_bytes()
        state = load_json(C4F_STATE)

        partial = load_json(
            C4F_PARTIAL_RED_EVIDENCE
        )

        subset_expected_sha = (
            (partial.get("subset") or {})
            .get("sha256")
        )

        subset_actual_sha = (
            digest(C4F_SUBSET)
            if C4F_SUBSET.is_file()
            else None
        )

        subset_green = (
            bool(subset_expected_sha)
            and subset_actual_sha
            == subset_expected_sha
        )

        evidence["subset"] = {
            "expected_sha256_from_frozen_c4f_evidence":
                subset_expected_sha,
            "actual_sha256":
                subset_actual_sha,
            "pass":
                subset_green,
        }
        evidence["checks"][
            "c4f_subset_matches_frozen_partial_evidence"
        ] = subset_green

        print(
            "C4F subset frozen-by-evidence:",
            "PASS" if subset_green else "FAIL",
        )

        if not subset_green:
            raise RuntimeError(
                "C4F subset artifact changed or is missing"
            )

        print()
        print("2. PARTIAL CHECKPOINT SUCCESS ROWS")
        print("-" * 120)

        operations = state.get("operations") or {}

        success_rows = {
            key: row
            for key, row in operations.items()
            if isinstance(row, dict)
            and row.get("status") == "SUCCESS"
        }

        regulation_candidates = [
            (key, row)
            for key, row in success_rows.items()
            if str(row.get("page_id"))
            == EXPECTED_REGULATION_PAGE_ID
        ]

        chapter_candidates = [
            (key, row)
            for key, row in success_rows.items()
            if str(row.get("page_id"))
            == EXPECTED_CHAPTER_PAGE_ID
        ]

        checkpoint_shape = (
            len(success_rows) == 2
            and len(regulation_candidates) == 1
            and len(chapter_candidates) == 1
        )

        evidence["checks"][
            "checkpoint_success_rows_exact"
        ] = checkpoint_shape

        print(
            "SUCCESS rows:",
            len(success_rows),
        )
        print(
            "regulation page row:",
            len(regulation_candidates),
        )
        print(
            "chapter page row:",
            len(chapter_candidates),
        )

        if not checkpoint_shape:
            raise RuntimeError(
                "Expected regulation/chapter SUCCESS rows not found"
            )

        regulation_operation_key, regulation_row = (
            regulation_candidates[0]
        )
        chapter_operation_key, chapter_row = (
            chapter_candidates[0]
        )

        checkpoint_title = str(
            regulation_row.get("title")
        )

        print(
            "regulation operation key repr:",
            repr(regulation_operation_key),
        )
        print(
            "checkpoint regulation title repr:",
            repr(checkpoint_title),
        )

        evidence["checkpoint_rows"] = {
            "regulation_operation_key":
                regulation_operation_key,
            "regulation_row":
                regulation_row,
            "chapter_operation_key":
                chapter_operation_key,
            "chapter_row":
                chapter_row,
        }

        print()
        print("3. LOCAL DETERMINISTIC publish_regulation PLAN")
        print("-" * 120)

        module = importlib.import_module(
            "modules.confluencer"
        )
        publish_regulation = getattr(
            module,
            "publish_regulation",
        )

        planner = PlanningTupleClient()

        planned_result = publish_regulation(
            reg_id="AIFMD_069A_C4F_D3",
            json_chunked_path=C4F_SUBSET,
            client=planner,
            root_page_id=PILOT_PAGE_ID,
        )

        planned_regulation = [
            row
            for row in planner.calls
            if row["parent_id"]
            == PILOT_PAGE_ID
        ]

        plan_shape_green = (
            planned_result
            == {
                "created": 4,
                "updated": 0,
                "failed": 0,
            }
            and len(planner.calls) == 4
            and len(planned_regulation) == 1
        )

        evidence["checks"][
            "local_plan_exact_four_with_one_regulation_root"
        ] = plan_shape_green

        print(
            "planned result:",
            planned_result,
        )
        print(
            "planned call count:",
            len(planner.calls),
        )

        if not plan_shape_green:
            raise RuntimeError(
                "Local deterministic publication plan changed"
            )

        planned_title = (
            planned_regulation[0]["title"]
        )

        planned_vs_checkpoint = (
            relationship(
                planned_title,
                checkpoint_title,
            )
        )

        evidence["local_plan"] = {
            "result": planned_result,
            "call_count": len(planner.calls),
            "regulation_title":
                title_profile(
                    planned_title
                ),
            "checkpoint_title":
                title_profile(
                    checkpoint_title
                ),
            "planned_vs_checkpoint":
                planned_vs_checkpoint,
        }

        print(
            "planned title repr:",
            repr(planned_title),
        )
        print(
            "planned length:",
            len(planned_title),
        )
        print(
            "checkpoint length:",
            len(checkpoint_title),
        )
        print(
            "planned == checkpoint:",
            planned_vs_checkpoint["exact"],
        )

        local_title_stable = (
            planned_vs_checkpoint["exact"]
        )
        evidence["checks"][
            "planned_title_equals_checkpoint_title"
        ] = local_title_stable

        if not local_title_stable:
            raise RuntimeError(
                "The local planned title no longer equals the frozen checkpoint title"
            )

        print()
        print("4. ENVIRONMENT / AUTH")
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
                env["space_key"]
                == TARGET_SPACE_KEY,
            "user_exact":
                env["user"]
                == TARGET_USER,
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
            "token_present":
                bool(env["password"]),
            "token_recorded":
                False,
        }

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
            current_user["status_code"]
            == 200
        )
        evidence["checks"][
            "authenticated_current_user_200"
        ] = auth_green

        print(
            "current user HTTP:",
            current_user["status_code"],
        )

        if not auth_green:
            raise RuntimeError(
                "Authentication no longer GREEN"
            )

        print()
        print("5. REGULATION PAGE 3047427 — REST V1 / V2")
        print("-" * 120)

        v1 = request_get(
            session,
            env["url"]
            + "/rest/api/content/"
            + EXPECTED_REGULATION_PAGE_ID,
            params={
                "expand":
                    "space,ancestors,version"
            },
        )

        v2 = request_get(
            session,
            env["url"]
            + "/api/v2/pages/"
            + EXPECTED_REGULATION_PAGE_ID,
        )

        v1_payload = v1.get("json")
        v2_payload = v2.get("json")

        v1_title = (
            str(
                (v1_payload or {})
                .get("title", "")
            )
        )
        v2_title = (
            str(
                (v2_payload or {})
                .get("title", "")
            )
        )

        v1_id = str(
            (v1_payload or {})
            .get("id", "")
        )
        v2_id = str(
            (v2_payload or {})
            .get("id", "")
        )

        v1_space_id = str(
            (
                (
                    (v1_payload or {})
                    .get("space")
                    or {}
                ).get("id")
            )
            or ""
        )
        v2_space_id = str(
            (v2_payload or {})
            .get("spaceId", "")
        )

        remote_identity_green = (
            v1["status_code"] == 200
            and v2["status_code"] == 200
            and v1_id
            == EXPECTED_REGULATION_PAGE_ID
            and v2_id
            == EXPECTED_REGULATION_PAGE_ID
            and v1_space_id
            == TARGET_SPACE_ID
            and v2_space_id
            == TARGET_SPACE_ID
        )

        evidence["checks"][
            "regulation_remote_identity_green_v1_v2"
        ] = remote_identity_green

        print(
            "v1 status/id/space:",
            v1["status_code"],
            v1_id,
            v1_space_id,
        )
        print(
            "v2 status/id/space:",
            v2["status_code"],
            v2_id,
            v2_space_id,
        )

        if not remote_identity_green:
            raise RuntimeError(
                "Regulation page identity no longer matches expected real page"
            )

        checkpoint_vs_v1 = relationship(
            checkpoint_title,
            v1_title,
        )
        checkpoint_vs_v2 = relationship(
            checkpoint_title,
            v2_title,
        )
        v1_vs_v2 = relationship(
            v1_title,
            v2_title,
        )

        evidence["remote_title"] = {
            "v1":
                title_profile(v1_title),
            "v2":
                title_profile(v2_title),
            "checkpoint_vs_v1":
                checkpoint_vs_v1,
            "checkpoint_vs_v2":
                checkpoint_vs_v2,
            "v1_vs_v2":
                v1_vs_v2,
        }

        print(
            "checkpoint title repr:",
            repr(checkpoint_title),
        )
        print(
            "REST v1 title repr:",
            repr(v1_title),
        )
        print(
            "REST v2 title repr:",
            repr(v2_title),
        )
        print(
            "lengths checkpoint/v1/v2:",
            len(checkpoint_title),
            len(v1_title),
            len(v2_title),
        )
        print(
            "checkpoint == v1:",
            checkpoint_vs_v1["exact"],
        )
        print(
            "checkpoint == v2:",
            checkpoint_vs_v2["exact"],
        )
        print(
            "v1 == v2:",
            v1_vs_v2["exact"],
        )
        print(
            "checkpoint/v1 first diff:",
            checkpoint_vs_v1[
                "first_difference"
            ],
        )
        print(
            "checkpoint/v2 first diff:",
            checkpoint_vs_v2[
                "first_difference"
            ],
        )

        print()
        print("6. TITLE TRANSFORMATION CLASSIFICATION")
        print("-" * 120)

        remote_consistent = (
            v1_title == v2_title
        )

        if (
            remote_consistent
            and checkpoint_vs_v1[
                "newline_to_space_equal"
            ]
        ):
            classification = (
                "CONFLUENCE_REGULATION_TITLE_NEWLINE_TO_SPACE_NORMALIZATION_CONFIRMED"
            )
            implication = (
                "The regulation page was created successfully; Confluence normalized "
                "embedded newline characters in the submitted title to spaces. "
                "The D2 strict title_exact failure is therefore a read-back oracle "
                "normalization issue, separate from the confirmed Article title collisions."
            )

        elif (
            remote_consistent
            and checkpoint_vs_v1[
                "collapse_whitespace_equal"
            ]
        ):
            classification = (
                "CONFLUENCE_REGULATION_TITLE_WHITESPACE_NORMALIZATION_CONFIRMED"
            )
            implication = (
                "The regulation page was created successfully and its remote title is "
                "semantically identical after whitespace normalization. The D2 strict "
                "title_exact failure is a read-back oracle normalization issue."
            )

        elif (
            remote_consistent
            and checkpoint_vs_v1[
                "b_is_prefix_of_a"
            ]
            and len(v1_title)
            < len(checkpoint_title)
        ):
            classification = (
                "CONFLUENCE_REGULATION_TITLE_PREFIX_TRUNCATION_CONFIRMED"
            )
            implication = (
                "The remote title is an exact shorter prefix of the submitted title. "
                "A title-length/truncation contract must be included in the forthcoming "
                "space-unique naming design before any resume."
            )

        elif (
            remote_consistent
            and checkpoint_vs_v1[
                "nfc_equal"
            ]
        ):
            classification = (
                "CONFLUENCE_REGULATION_TITLE_UNICODE_NORMALIZATION_CONFIRMED"
            )
            implication = (
                "The remote title differs only by Unicode normalization. Read-back "
                "comparison should use the proven normalization contract."
            )

        elif remote_consistent:
            classification = (
                "CONFLUENCE_REGULATION_TITLE_OTHER_TRANSFORMATION_CONFIRMED"
            )
            implication = (
                "REST v1 and v2 agree on the stored title, but it differs from the "
                "submitted checkpoint title in a way not explained by the tested "
                "whitespace, Unicode, or prefix transformations. Preserve evidence "
                "and inspect the reported first-difference anatomy before patching."
            )

        else:
            classification = (
                "CONFLUENCE_REGULATION_TITLE_V1_V2_READBACK_DIVERGENCE"
            )
            implication = (
                "REST v1 and v2 return different titles for the same page. Do not "
                "change naming or resume C4F until that API divergence is reconciled."
            )

        evidence["classification"] = (
            classification
        )
        evidence["implication"] = implication
        evidence["status"] = (
            "DIAGNOSTIC_COMPLETE"
        )

        print(
            "classification:",
            classification,
        )
        print(
            "implication:",
            implication,
        )

        state_after = C4F_STATE.read_bytes()
        state_unchanged = (
            state_after == state_before
        )

        evidence["checks"][
            "checkpoint_byte_identical_after_diagnostic"
        ] = state_unchanged

        print(
            "checkpoint unchanged:",
            state_unchanged,
        )

        if not state_unchanged:
            raise RuntimeError(
                "C4F checkpoint changed during GET-only D3"
            )

    except Exception as exc:
        evidence["status"] = "HARNESS_RED"
        evidence["classification"] = (
            "C4F_D3_HARNESS_OR_PRECONDITION_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D3 HARNESS RED:",
            evidence["error"],
        )

    finally:
        requests.sessions.Session.request = (
            original_request
        )

        evidence["network_requests"] = (
            network_rows
        )
        evidence[
            "network_write_attempts"
        ] = write_attempts
        evidence["checks"][
            "get_only_network"
        ] = (
            write_attempts == []
        )
        evidence["production_modified"] = False
        evidence[
            "real_confluence_write_invoked"
        ] = False
        evidence["state_sha256_final"] = (
            digest(C4F_STATE)
            if C4F_STATE.is_file()
            else None
        )
        evidence["finished_at_utc"] = (
            datetime.now(
                timezone.utc
            ).isoformat()
        )
        evidence["secrets"] = {
            "api_token_recorded": False,
            "authorization_header_recorded":
                False,
        }

        RUNS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        evidence_path = (
            RUNS_DIR
            / (
                run_id
                + "_regulation_title_normalization_anatomy.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite D3 evidence"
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
            "C4F state SHA256:",
            (
                digest(C4F_STATE)
                if C4F_STATE.is_file()
                else None
            ),
        )

    if evidence["status"] == (
        "DIAGNOSTIC_COMPLETE"
    ):
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
