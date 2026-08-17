"""
P1-07C4F-D7 — DISTINCT POST-PATCH SPACE-UNIQUE TITLE BEHAVIORAL CERTIFICATION

This is the DISTINCT behavioral GREEN for the D6 production patch.

It MUST NOT be confused with the D6 guarded patch applicator/smoke.

Scope
-----
Certify the patched production:

    modules/confluencer.py
    SHA256 de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952

against the D4/D5 frozen target contract:

VISIBLE TITLE
    normalize CR/LF newlines to spaces
    + " — "
    + reg_id

OPERATION IDENTITY
    unchanged:
    - structural operation keys use historical/base title
    - legal source/article keys remain source:<metadata.id>

The certification performs:
1. frozen evidence/backup/production gates;
2. API/static contract checks;
3. exact AIFMD 069A behavior through BOTH control-plane and legacy paths;
4. isolated real PublicationControlPlane first-run + SUCCESS restart, proving
   zero delegate replay and byte-identical state;
5. compatibility replay against a TEMPORARY COPY of the real partial C4F
   checkpoint, proving the D6 rendering patch did not change operation identity;
6. full 256-document / 5,910-page post-patch audit using the REAL patched
   publish_regulation() and an in-memory fake client:
      - exact suffix on every page;
      - no CR/LF in any emitted visible title;
      - zero exact space-wide collisions;
      - zero NFC+casefold collisions;
      - exact per-document page counts/results preserved from D4;
7. hard zero-HTTP guard;
8. real C4F checkpoint, production, backup and Stage4 immutability seals.

This harness performs NO real Confluence mutation and never writes the real C4F
checkpoint.

Expected classification:
    DISTINCT_POST_PATCH_SPACE_UNIQUE_TITLE_BEHAVIORAL_GREEN
"""

from __future__ import annotations

from collections import defaultdict
import copy
from hashlib import sha256
import importlib
import inspect
import json
from pathlib import Path
import shutil
import sys
import tempfile
from typing import Any
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"

BACKUP = (
    ROOT
    / "modules"
    / "confluencer.py.p1_07c4f_d6_pre_patch.bak"
)

D6_CANDIDATE = (
    ROOT
    / "tests_manual"
    / ".p1_07c4f_d6_confluencer_candidate.py"
)

D6_HARNESS = (
    ROOT
    / "tests_manual"
    / "apply_p1_07c4f_d6_guarded_space_unique_visible_title_patch.py"
)

D6_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d6"
    / "guarded_space_unique_title_patch_evidence.json"
)

D5_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d5"
    / "20260817T012629.341095Z_distinct_local_space_unique_title_contract_red.json"
)

D4_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d4"
    / "runs"
    / "20260817T012313.336770Z_full_stage4_space_unique_title_strategy_audit.json"
)

D3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d3"
    / "runs"
    / "20260817T012013.028018Z_regulation_title_normalization_anatomy.json"
)

D2_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d2"
    / "runs"
    / "20260817T011554.421654Z_space_wide_title_collision_anatomy_v2.json"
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

STAGE4_ROOT = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "stage4_worktree"
)

STAGE4_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d7"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "distinct_post_patch_space_unique_title_behavioral_green.json"
)

EXPECTED_PRODUCTION_SHA256 = (
    "de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952"
)

EXPECTED_PREPATCH_SHA256 = (
    "b055aaf523c34947aa4346800e70e215a4211ec15898babb4c60170496ed1ac7"
)

EXPECTED_CONTROL_PLANE_METHOD_SHA256 = (
    "9c99f58c9c53346d9bebff85a0bc498693ee72cc9e3c9fb69fa0cf44a9cc51e9"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        EXPECTED_PRODUCTION_SHA256,
    "modules/confluencer.py.p1_07c4f_d6_pre_patch.bak":
        EXPECTED_PREPATCH_SHA256,
    "tests_manual/.p1_07c4f_d6_confluencer_candidate.py":
        EXPECTED_PRODUCTION_SHA256,
    "tests_manual/apply_p1_07c4f_d6_guarded_space_unique_visible_title_patch.py":
        "7092f943abcb907d17797e08a2cac8d4ee6000d3c3f24030bb218931650013d9",
    "tests_manual/test_p1_07c4f_d6/guarded_space_unique_title_patch_evidence.json":
        "1055a1452331ac8b9b928a69615d26708a4a00649a2e0151d0201c9abc16e3da",
    "tests_manual/test_p1_07c4f_d5/20260817T012629.341095Z_distinct_local_space_unique_title_contract_red.json":
        "41ceb534b99c45fddd4067563381e202906bf401811dd89e6d3cdb24deeb02f7",
    "tests_manual/test_p1_07c4f_d4/runs/20260817T012313.336770Z_full_stage4_space_unique_title_strategy_audit.json":
        "b294ce5a40c97019ade7e602276a4d55f2d1fba13d8c6fb8a59ab7d6bc81a99e",
    "tests_manual/test_p1_07c4f_d3/runs/20260817T012013.028018Z_regulation_title_normalization_anatomy.json":
        "c76c8c25279b35eb3a444ce315068c6ac9ae5e7f99d1d42996922b07ca87e2a7",
    "tests_manual/test_p1_07c4f_d2/runs/20260817T011554.421654Z_space_wide_title_collision_anatomy_v2.json":
        "330fc8be5e26969aa0510df1be4e508c433a102c10265ff3dc58559a41b157cd",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

EXPECTED_STAGE4_DOCS = 256
EXPECTED_TOTAL_PAGES = 5910

REG_ID = "02011L0061-20260416"
ROOT_PAGE_ID = "2981890"

RAW_REGULATION_TITLE = (
    "Directive 2011/61/EU of the European Parliament and of the Council\n"
    "of 8 June 2011\n"
    "on Alternative Investment Fund Managers and amending Directives "
    "2003/41/EC and 2009/65/EC and Regulations (EC) No 1060/2009 and "
    "(EU) No 1095/2010\n"
    "(Text with E"
)

RAW_CHAPTER_TITLE = (
    "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS : "
    "TRANSITIONAL AND FINAL PROVISIONS"
)

ARTICLE_69A_TITLE = (
    "Article 69a : Assessment of the passport regime"
)

ARTICLE_69_DASH_A_TITLE = (
    "Article 69-a : Other review"
)

SOURCE_69A = (
    "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
    "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69a > 069A"
)

SOURCE_69_DASH_A = (
    "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > "
    "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69-a > 069A"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def write_json(
    path: Path,
    payload: Any,
) -> None:
    if path.exists():
        raise RuntimeError(
            f"Refusing to overwrite immutable D7 evidence: {path}"
        )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )


def normalize_title(value: str) -> str:
    return (
        str(value)
        .replace("\r\n", " ")
        .replace("\r", " ")
        .replace("\n", " ")
    )


def expected_visible_title(
    base_title: str,
    reg_id: str,
) -> str:
    return (
        normalize_title(base_title)
        + " — "
        + str(reg_id)
    )


def casefold_key(value: str) -> str:
    return unicodedata.normalize(
        "NFC",
        str(value),
    ).casefold()


def source_segment(
    source: str,
    node,
) -> str:
    return (
        inspect.getsource(node)
        if False
        else (
            __import__("ast")
            .get_source_segment(
                source,
                node,
            )
            or ""
        )
    )


def control_plane_method_hash(
    source: str,
) -> str:
    import ast

    tree = ast.parse(source)

    control = next(
        (
            node
            for node in tree.body
            if isinstance(
                node,
                ast.ClassDef,
            )
            and node.name
            == "PublicationControlPlane"
        ),
        None,
    )

    if control is None:
        raise RuntimeError(
            "PublicationControlPlane missing"
        )

    method = next(
        (
            node
            for node in control.body
            if isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                ),
            )
            and node.name
            == "create_or_update_page"
        ),
        None,
    )

    if method is None:
        raise RuntimeError(
            "PublicationControlPlane.create_or_update_page missing"
        )

    text = (
        ast.get_source_segment(
            source,
            method,
        )
        or ""
    )

    return sha256(
        text.encode("utf-8")
    ).hexdigest()


class RecordingControlPlane:
    def __init__(
        self,
        prefix: str = "d7-page",
    ):
        self.prefix = prefix
        self.calls: list[dict[str, Any]] = []
        self.counter = 0

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        result = (
            f"{self.prefix}-{self.counter}",
            "created",
        )

        self.calls.append(
            {
                "operation_key":
                    str(operation_key),
                "title":
                    str(title),
                "body":
                    str(body),
                "parent_id":
                    str(parent_id),
                "result":
                    result,
            }
        )

        return result


class RecordingLegacyClient:
    def __init__(
        self,
        prefix: str = "d7-page",
    ):
        self.prefix = prefix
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
            f"{self.prefix}-{self.counter}",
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
                "result":
                    result,
            }
        )

        return result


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
                    [repr(x) for x in args],
                "kwargs":
                    {
                        str(k): repr(v)
                        for k, v
                        in kwargs.items()
                    },
            }
        )
        raise AssertionError(
            "publish_regulation bypassed control_plane"
        )


class TupleDelegate:
    def __init__(
        self,
        prefix: str,
    ):
        self.prefix = prefix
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
            f"{self.prefix}-{self.counter}",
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
                "result":
                    result,
            }
        )

        return result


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
                    str(title),
                "parent_id":
                    str(parent_id),
            }
        )
        raise AssertionError(
            "Frozen partial-state replay reached delegate unexpectedly"
        )


class FullAuditClient:
    def __init__(
        self,
        reg_id: str,
        all_rows: list[dict[str, Any]],
    ):
        self.reg_id = reg_id
        self.all_rows = all_rows
        self.calls: list[dict[str, Any]] = []
        self.counter = 0

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        self.counter += 1

        row = {
            "reg_id":
                self.reg_id,
            "call_index":
                self.counter,
            "title":
                str(title),
            "body_nonempty":
                bool(str(body)),
            "parent_id":
                str(parent_id),
        }

        self.calls.append(row)
        self.all_rows.append(row)

        return (
            f"audit-{self.reg_id}-{self.counter}",
            "created",
        )


def aifmd_expected_titles() -> list[str]:
    return [
        expected_visible_title(
            RAW_REGULATION_TITLE,
            REG_ID,
        ),
        expected_visible_title(
            RAW_CHAPTER_TITLE,
            REG_ID,
        ),
        expected_visible_title(
            ARTICLE_69A_TITLE,
            REG_ID,
        ),
        expected_visible_title(
            ARTICLE_69_DASH_A_TITLE,
            REG_ID,
        ),
    ]


def aifmd_expected_keys(
    first_page_id: str,
) -> list[str]:
    return [
        (
            "page:"
            + ROOT_PAGE_ID
            + ":"
            + RAW_REGULATION_TITLE
        ),
        (
            "page:"
            + first_page_id
            + ":"
            + RAW_CHAPTER_TITLE
        ),
        (
            "source:"
            + SOURCE_69A
        ),
        (
            "source:"
            + SOURCE_69_DASH_A
        ),
    ]


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D7 — DISTINCT POST-PATCH SPACE-UNIQUE TITLE BEHAVIORAL CERTIFICATION"
    )
    print("=" * 120)

    evidence: dict[str, Any] = {
        "phase":
            "P1-07C4F-D7",
        "status":
            "RUNNING",
        "classification":
            None,
        "checks":
            {},
        "network_attempts":
            [],
        "error":
            None,
    }

    import requests

    original_request = (
        requests.sessions.Session.request
    )
    network_attempts = []

    def block_all_http(
        session,
        method,
        url,
        *args,
        **kwargs,
    ):
        network_attempts.append(
            {
                "method":
                    str(method).upper(),
                "url":
                    str(url).split(
                        "?", 1
                    )[0],
            }
        )
        raise AssertionError(
            "HTTP IS FORBIDDEN IN C4F-D7"
        )

    requests.sessions.Session.request = (
        block_all_http
    )

    production_before = (
        PRODUCTION.read_bytes()
    )
    state_before = (
        C4F_STATE.read_bytes()
    )
    stage4_sums_before = (
        STAGE4_SUMS.read_bytes()
    )
    backup_before = (
        BACKUP.read_bytes()
    )

    try:
        print()
        print(
            "1. FROZEN POST-PATCH / HISTORICAL CHAIN"
        )
        print("-" * 120)

        hash_rows = {}
        frozen_green = True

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

            hash_rows[relative] = {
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

        evidence["frozen_hashes"] = (
            hash_rows
        )
        evidence["checks"][
            "frozen_post_patch_chain_green"
        ] = frozen_green

        if not frozen_green:
            raise RuntimeError(
                "Frozen post-patch chain changed"
            )

        d6 = load_json(
            D6_EVIDENCE
        )
        d5 = load_json(
            D5_EVIDENCE
        )
        d4 = load_json(
            D4_EVIDENCE
        )

        d6_green = (
            d6.get("status")
            == "PATCH_APPLIED_GUARDED_GREEN"
            and d6.get(
                "classification"
            )
            == "GUARDED_SPACE_UNIQUE_VISIBLE_TITLE_PATCH_GREEN"
            and d6.get(
                "production_sha256_final"
            )
            == EXPECTED_PRODUCTION_SHA256
            and d6.get(
                "c4f_state_sha256_final"
            )
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c4f/real_publication_state.json"
            ]
            and d6.get(
                "stage4_sums_sha256_final"
            )
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt"
            ]
        )

        d5_red = (
            d5.get("status")
            == "RED"
            and d5.get(
                "classification"
            )
            == "CLEAN_PRODUCT_SPACE_UNIQUE_TITLE_CONTRACT_RED"
        )

        d4_green = (
            d4.get("status")
            == "GREEN"
            and d4.get(
                "classification"
            )
            == "FULL_STAGE4_SPACE_UNIQUE_REG_ID_SUFFIX_STRATEGY_GREEN"
        )

        evidence["checks"][
            "d6_guarded_patch_green"
        ] = d6_green
        evidence["checks"][
            "d5_clean_product_red_frozen"
        ] = d5_red
        evidence["checks"][
            "d4_full_stage4_target_green_frozen"
        ] = d4_green

        print(
            "D6 guarded patch:",
            "PASS" if d6_green else "FAIL",
        )
        print(
            "D5 clean product RED:",
            "PASS" if d5_red else "FAIL",
        )
        print(
            "D4 target audit GREEN:",
            "PASS" if d4_green else "FAIL",
        )

        if not (
            d6_green
            and d5_red
            and d4_green
        ):
            raise RuntimeError(
                "D4/D5/D6 semantic chain failed"
            )

        print()
        print(
            "2. PATCHED API / STATIC CONTRACT"
        )
        print("-" * 120)

        confluencer = importlib.import_module(
            "modules.confluencer"
        )

        publish_regulation = getattr(
            confluencer,
            "publish_regulation",
            None,
        )
        control_cls = getattr(
            confluencer,
            "PublicationControlPlane",
            None,
        )
        visible_fn = getattr(
            confluencer,
            "_confluence_visible_title",
            None,
        )

        production_source = (
            PRODUCTION.read_text(
                encoding="utf-8"
            )
        )

        static_checks = {
            "publish_regulation_exists":
                callable(
                    publish_regulation
                ),
            "PublicationControlPlane_exists":
                inspect.isclass(
                    control_cls
                ),
            "visible_title_helper_exists":
                callable(
                    visible_fn
                ),
            "publish_signature_exact":
                (
                    callable(
                        publish_regulation
                    )
                    and list(
                        inspect.signature(
                            publish_regulation
                        ).parameters
                    )
                    == [
                        "reg_id",
                        "json_chunked_path",
                        "client",
                        "root_page_id",
                        "control_plane",
                    ]
                ),
            "control_plane_write_signature_exact":
                (
                    inspect.isclass(
                        control_cls
                    )
                    and list(
                        inspect.signature(
                            control_cls.create_or_update_page
                        ).parameters
                    )
                    == [
                        "self",
                        "operation_key",
                        "title",
                        "body",
                        "parent_id",
                    ]
                ),
            "control_plane_method_hash_unchanged":
                (
                    control_plane_method_hash(
                        production_source
                    )
                    == EXPECTED_CONTROL_PLANE_METHOD_SHA256
                ),
        }

        helper_examples = {}

        if callable(
            visible_fn
        ):
            helper_examples = {
                "newline":
                    visible_fn(
                        "A\nB",
                        "REG",
                    ),
                "crlf":
                    visible_fn(
                        "A\r\nB",
                        "REG",
                    ),
                "plain":
                    visible_fn(
                        "Article 1",
                        "REG",
                    ),
            }

            static_checks[
                "visible_title_helper_exact_examples"
            ] = (
                helper_examples
                == {
                    "newline":
                        "A B — REG",
                    "crlf":
                        "A B — REG",
                    "plain":
                        "Article 1 — REG",
                }
            )

        for name, passed in static_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        evidence["static_contract"] = {
            "checks":
                static_checks,
            "helper_examples":
                helper_examples,
            "control_plane_method_sha256":
                control_plane_method_hash(
                    production_source
                ),
        }

        evidence["checks"][
            "patched_static_contract_green"
        ] = all(
            static_checks.values()
        )

        if not all(
            static_checks.values()
        ):
            raise RuntimeError(
                "Patched static/API contract failed"
            )

        print()
        print(
            "3. EXACT AIFMD 069A — CONTROL-PLANE PATH"
        )
        print("-" * 120)

        cp_fake = (
            RecordingControlPlane(
                prefix="d7-page",
            )
        )
        bypass = BypassSentinel()

        cp_result = publish_regulation(
            reg_id=REG_ID,
            json_chunked_path=C4F_SUBSET,
            client=bypass,
            root_page_id=ROOT_PAGE_ID,
            control_plane=cp_fake,
        )

        cp_titles = [
            row["title"]
            for row in cp_fake.calls
        ]
        cp_keys = [
            row["operation_key"]
            for row in cp_fake.calls
        ]

        expected_titles = (
            aifmd_expected_titles()
        )
        expected_keys = (
            aifmd_expected_keys(
                "d7-page-1"
            )
        )

        cp_checks = {
            "result_exact":
                cp_result
                == {
                    "created": 4,
                    "updated": 0,
                    "failed": 0,
                },
            "four_calls":
                len(
                    cp_fake.calls
                )
                == 4,
            "direct_client_bypass_zero":
                bypass.calls
                == [],
            "visible_titles_exact":
                cp_titles
                == expected_titles,
            "visible_titles_crlf_free":
                all(
                    "\n" not in title
                    and "\r" not in title
                    for title
                    in cp_titles
                ),
            "operation_keys_exact_legacy_identity":
                cp_keys
                == expected_keys,
            "source_metadata_id_keys_exact":
                set(
                    cp_keys[2:]
                )
                == {
                    "source:"
                    + SOURCE_69A,
                    "source:"
                    + SOURCE_69_DASH_A,
                },
            "all_bodies_nonempty":
                all(
                    bool(
                        row["body"]
                    )
                    for row
                    in cp_fake.calls
                ),
            "hierarchy_exact":
                (
                    cp_fake.calls[0][
                        "parent_id"
                    ]
                    == ROOT_PAGE_ID
                    and cp_fake.calls[1][
                        "parent_id"
                    ]
                    == "d7-page-1"
                    and cp_fake.calls[2][
                        "parent_id"
                    ]
                    == "d7-page-2"
                    and cp_fake.calls[3][
                        "parent_id"
                    ]
                    == "d7-page-2"
                ),
        }

        for name, passed in cp_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        evidence["aifmd_control_plane"] = {
            "checks":
                cp_checks,
            "result":
                cp_result,
            "titles":
                cp_titles,
            "operation_keys":
                cp_keys,
        }
        evidence["checks"][
            "aifmd_control_plane_path_green"
        ] = all(
            cp_checks.values()
        )

        if not all(
            cp_checks.values()
        ):
            raise RuntimeError(
                "AIFMD control-plane path failed"
            )

        print()
        print(
            "4. EXACT AIFMD 069A — LEGACY PATH"
        )
        print("-" * 120)

        legacy = (
            RecordingLegacyClient(
                prefix="d7-legacy-page",
            )
        )

        legacy_result = publish_regulation(
            reg_id=REG_ID,
            json_chunked_path=C4F_SUBSET,
            client=legacy,
            root_page_id=ROOT_PAGE_ID,
        )

        legacy_titles = [
            row["title"]
            for row in legacy.calls
        ]

        legacy_checks = {
            "result_exact":
                legacy_result
                == {
                    "created": 4,
                    "updated": 0,
                    "failed": 0,
                },
            "four_calls":
                len(
                    legacy.calls
                )
                == 4,
            "visible_titles_exact":
                legacy_titles
                == expected_titles,
            "visible_titles_crlf_free":
                all(
                    "\n" not in title
                    and "\r" not in title
                    for title
                    in legacy_titles
                ),
            "all_bodies_nonempty":
                all(
                    bool(
                        row["body"]
                    )
                    for row
                    in legacy.calls
                ),
        }

        for name, passed in legacy_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        evidence["aifmd_legacy"] = {
            "checks":
                legacy_checks,
            "result":
                legacy_result,
            "titles":
                legacy_titles,
        }
        evidence["checks"][
            "aifmd_legacy_path_green"
        ] = all(
            legacy_checks.values()
        )

        if not all(
            legacy_checks.values()
        ):
            raise RuntimeError(
                "AIFMD legacy path failed"
            )

        print()
        print(
            "5. ISOLATED REAL PublicationControlPlane — SUCCESS RESTART"
        )
        print("-" * 120)

        with tempfile.TemporaryDirectory(
            prefix="p1_07c4f_d7_restart_"
        ) as td:
            state_path = (
                Path(td)
                / "state.json"
            )

            first_delegate = (
                TupleDelegate(
                    "restart-page"
                )
            )

            first_cp = control_cls(
                client=first_delegate,
                state_path=state_path,
                max_pages=4,
                max_retries=2,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            first_bypass = (
                BypassSentinel()
            )

            first_result = (
                publish_regulation(
                    reg_id=REG_ID,
                    json_chunked_path=C4F_SUBSET,
                    client=first_bypass,
                    root_page_id=ROOT_PAGE_ID,
                    control_plane=first_cp,
                )
            )

            first_state_bytes = (
                state_path.read_bytes()
            )
            first_state = load_json(
                state_path
            )

            restart_delegate = (
                TupleDelegate(
                    "SHOULD-NOT-BE-USED"
                )
            )

            restart_cp = control_cls(
                client=restart_delegate,
                state_path=state_path,
                max_pages=0,
                max_retries=2,
                dry_run=False,
                sleep_fn=lambda seconds: None,
            )

            restart_bypass = (
                BypassSentinel()
            )

            restart_result = (
                publish_regulation(
                    reg_id=REG_ID,
                    json_chunked_path=C4F_SUBSET,
                    client=restart_bypass,
                    root_page_id=ROOT_PAGE_ID,
                    control_plane=restart_cp,
                )
            )

            restart_state_bytes = (
                state_path.read_bytes()
            )

            restart_checks = {
                "first_result_exact":
                    first_result
                    == {
                        "created": 4,
                        "updated": 0,
                        "failed": 0,
                    },
                "first_delegate_four_calls":
                    len(
                        first_delegate.calls
                    )
                    == 4,
                "first_bypass_zero":
                    first_bypass.calls
                    == [],
                "state_four_success":
                    (
                        len(
                            (
                                first_state.get(
                                    "operations"
                                )
                                or {}
                            )
                        )
                        == 4
                        and all(
                            row.get(
                                "status"
                            )
                            == "SUCCESS"
                            for row
                            in (
                                first_state.get(
                                    "operations"
                                )
                                or {}
                            ).values()
                        )
                    ),
                "state_visible_titles_exact":
                    (
                        {
                            row.get(
                                "title"
                            )
                            for row
                            in (
                                first_state.get(
                                    "operations"
                                )
                                or {}
                            ).values()
                        }
                        == set(
                            expected_titles
                        )
                    ),
                "restart_result_exact":
                    restart_result
                    == first_result,
                "restart_delegate_zero":
                    restart_delegate.calls
                    == [],
                "restart_bypass_zero":
                    restart_bypass.calls
                    == [],
                "restart_state_byte_identical":
                    restart_state_bytes
                    == first_state_bytes,
            }

            for name, passed in restart_checks.items():
                print(
                    name + ":",
                    "PASS"
                    if passed
                    else "FAIL",
                )

            evidence["isolated_restart"] = {
                "checks":
                    restart_checks,
                "first_result":
                    first_result,
                "restart_result":
                    restart_result,
                "first_delegate_calls":
                    first_delegate.calls,
                "restart_delegate_calls":
                    restart_delegate.calls,
                "state":
                    first_state,
                "state_sha256":
                    sha256(
                        first_state_bytes
                    ).hexdigest(),
            }

            evidence["checks"][
                "isolated_success_restart_green"
            ] = all(
                restart_checks.values()
            )

            if not all(
                restart_checks.values()
            ):
                raise RuntimeError(
                    "Isolated real control-plane SUCCESS restart failed"
                )

        print()
        print(
            "6. FROZEN REAL PARTIAL C4F CHECKPOINT COMPATIBILITY — TEMP COPY"
        )
        print("-" * 120)

        real_state = load_json(
            C4F_STATE
        )
        real_ops = (
            real_state.get(
                "operations"
            )
            or {}
        )

        real_success = {
            key: row
            for key, row
            in real_ops.items()
            if row.get(
                "status"
            )
            == "SUCCESS"
        }

        real_non_success = {
            key: row
            for key, row
            in real_ops.items()
            if row.get(
                "status"
            )
            != "SUCCESS"
        }

        expected_real_success_keys = {
            (
                "page:"
                + ROOT_PAGE_ID
                + ":"
                + RAW_REGULATION_TITLE
            ),
            (
                "page:3047427:"
                + RAW_CHAPTER_TITLE
            ),
        }

        expected_real_source_keys = {
            "source:"
            + SOURCE_69A,
            "source:"
            + SOURCE_69_DASH_A,
        }

        frozen_shape_checks = {
            "four_operations":
                len(
                    real_ops
                )
                == 4,
            "two_success":
                len(
                    real_success
                )
                == 2,
            "two_non_success":
                len(
                    real_non_success
                )
                == 2,
            "success_operation_keys_exact":
                set(
                    real_success
                )
                == expected_real_success_keys,
            "non_success_source_keys_exact":
                set(
                    real_non_success
                )
                == expected_real_source_keys,
            "successful_page_ids_exact":
                {
                    str(
                        row.get(
                            "page_id"
                        )
                    )
                    for row
                    in real_success.values()
                }
                == {
                    "3047427",
                    "3080230",
                },
        }

        for name, passed in frozen_shape_checks.items():
            print(
                "state_"
                + name
                + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            frozen_shape_checks.values()
        ):
            raise RuntimeError(
                "Frozen real partial C4F checkpoint shape changed"
            )

        non_success_statuses = {
            key:
                row.get(
                    "status"
                )
            for key, row
            in real_non_success.items()
        }

        partial_replay = {
            "status_by_non_success_operation":
                non_success_statuses,
        }

        if set(
            non_success_statuses.values()
        ) == {
            "EXHAUSTED"
        }:
            with tempfile.TemporaryDirectory(
                prefix="p1_07c4f_d7_partial_"
            ) as td:
                copied_state = (
                    Path(td)
                    / "state.json"
                )

                shutil.copyfile(
                    C4F_STATE,
                    copied_state,
                )

                copied_before = (
                    copied_state.read_bytes()
                )

                never = (
                    NeverDelegate()
                )

                copied_cp = control_cls(
                    client=never,
                    state_path=copied_state,
                    max_pages=4,
                    max_retries=2,
                    dry_run=False,
                    sleep_fn=lambda seconds: None,
                )

                copied_bypass = (
                    BypassSentinel()
                )

                copied_result = (
                    publish_regulation(
                        reg_id=REG_ID,
                        json_chunked_path=C4F_SUBSET,
                        client=copied_bypass,
                        root_page_id=ROOT_PAGE_ID,
                        control_plane=copied_cp,
                    )
                )

                copied_after = (
                    copied_state.read_bytes()
                )

                compatibility_checks = {
                    "delegate_zero":
                        never.calls
                        == [],
                    "bypass_zero":
                        copied_bypass.calls
                        == [],
                    "copied_state_byte_identical":
                        copied_after
                        == copied_before,
                    "result_preserves_two_success_two_failures":
                        copied_result
                        == {
                            "created": 2,
                            "updated": 0,
                            "failed": 2,
                        },
                }

                partial_replay[
                    "mode"
                ] = (
                    "EXHAUSTED_FULL_NO_DELEGATE_REPLAY"
                )
                partial_replay[
                    "result"
                ] = copied_result
                partial_replay[
                    "checks"
                ] = compatibility_checks

                for name, passed in compatibility_checks.items():
                    print(
                        name + ":",
                        "PASS"
                        if passed
                        else "FAIL",
                    )

                partial_compat_green = all(
                    compatibility_checks.values()
                )

        else:
            # Even if a historical non-success row is FAILED rather than
            # EXHAUSTED, D7 must not exercise it because that could legitimately
            # call the delegate on the TEMP copy. Identity compatibility is
            # still proven by the exact frozen operation-key set above.
            partial_replay[
                "mode"
            ] = (
                "STATIC_OPERATION_KEY_COMPATIBILITY_ONLY_NON_EXHAUSTED_PRESENT"
            )
            partial_replay[
                "checks"
            ] = {
                "exact_frozen_operation_key_sets":
                    all(
                        frozen_shape_checks.values()
                    )
            }
            partial_compat_green = all(
                frozen_shape_checks.values()
            )

            print(
                "non-success rows are not all EXHAUSTED; "
                "network/delegate replay intentionally not exercised."
            )

        evidence[
            "real_partial_checkpoint_compatibility"
        ] = {
            "shape_checks":
                frozen_shape_checks,
            **partial_replay,
        }

        evidence["checks"][
            "real_partial_checkpoint_identity_compatible"
        ] = partial_compat_green

        if not partial_compat_green:
            raise RuntimeError(
                "Patched production is not compatible with frozen real operation identity"
            )

        print()
        print(
            "7. FULL SEALED STAGE4 POST-PATCH AUDIT — ALL 256 DOCUMENTS"
        )
        print("-" * 120)

        chunked_files = sorted(
            STAGE4_ROOT.glob(
                "*/json/*_chunked.json"
            )
        )

        reg_ids = [
            path.parents[1].name
            for path in chunked_files
        ]

        discovery_green = (
            len(
                chunked_files
            )
            == EXPECTED_STAGE4_DOCS
            and len(
                set(
                    reg_ids
                )
            )
            == EXPECTED_STAGE4_DOCS
        )

        print(
            "documents:",
            len(
                chunked_files
            ),
        )
        print(
            "unique reg_ids:",
            len(
                set(
                    reg_ids
                )
            ),
        )
        print(
            "discovery:",
            "PASS"
            if discovery_green
            else "FAIL",
        )

        if not discovery_green:
            raise RuntimeError(
                "Sealed Stage4 discovery changed"
            )

        d4_planning_rows = (
            (
                d4.get(
                    "planning"
                )
                or {}
            ).get(
                "document_results"
            )
            or []
        )

        d4_expected = {
            str(
                row.get(
                    "reg_id"
                )
            ): {
                "call_count":
                    int(
                        row.get(
                            "call_count"
                        )
                    ),
                "result":
                    row.get(
                        "result"
                    ),
            }
            for row in d4_planning_rows
        }

        if len(
            d4_expected
        ) != EXPECTED_STAGE4_DOCS:
            raise RuntimeError(
                "D4 per-document planning oracle does not contain 256 documents"
            )

        all_rows: list[
            dict[str, Any]
        ] = []
        post_doc_results = []
        failed_docs = []
        per_doc_mismatches = []

        for index, path in enumerate(
            chunked_files,
            start=1,
        ):
            reg_id = (
                path.parents[1].name
            )

            client = (
                FullAuditClient(
                    reg_id,
                    all_rows,
                )
            )

            try:
                result = (
                    publish_regulation(
                        reg_id=reg_id,
                        json_chunked_path=path,
                        client=client,
                        root_page_id=(
                            "d7-audit-root:"
                            + reg_id
                        ),
                    )
                )
            except Exception as exc:
                failed_docs.append(
                    {
                        "reg_id":
                            reg_id,
                        "error":
                            (
                                f"{type(exc).__name__}: {exc}"
                            ),
                    }
                )
                continue

            observed = {
                "reg_id":
                    reg_id,
                "call_count":
                    len(
                        client.calls
                    ),
                "result":
                    result,
            }
            post_doc_results.append(
                observed
            )

            expected = (
                d4_expected.get(
                    reg_id
                )
            )

            if (
                expected is None
                or expected[
                    "call_count"
                ]
                != observed[
                    "call_count"
                ]
                or expected[
                    "result"
                ]
                != observed[
                    "result"
                ]
            ):
                per_doc_mismatches.append(
                    {
                        "reg_id":
                            reg_id,
                        "expected":
                            expected,
                        "observed":
                            observed,
                    }
                )

            if (
                index % 25 == 0
                or index
                == len(
                    chunked_files
                )
            ):
                print(
                    f"audited {index}/{len(chunked_files)}; "
                    f"page operations={len(all_rows)}"
                )

        total_pages = len(
            all_rows
        )

        exact_groups: dict[
            str,
            list[dict[str, Any]],
        ] = defaultdict(list)

        casefold_groups: dict[
            str,
            list[dict[str, Any]],
        ] = defaultdict(list)

        for row in all_rows:
            exact_groups[
                row["title"]
            ].append(
                row
            )
            casefold_groups[
                casefold_key(
                    row["title"]
                )
            ].append(
                row
            )

        exact_collisions = {
            key: rows
            for key, rows
            in exact_groups.items()
            if len(
                rows
            )
            > 1
        }

        casefold_collisions = {
            key: rows
            for key, rows
            in casefold_groups.items()
            if len(
                rows
            )
            > 1
        }

        suffix_mismatches = [
            {
                "reg_id":
                    row["reg_id"],
                "title":
                    row["title"],
            }
            for row in all_rows
            if not row[
                "title"
            ].endswith(
                " — "
                + row[
                    "reg_id"
                ]
            )
        ]

        crlf_mismatches = [
            {
                "reg_id":
                    row["reg_id"],
                "title_repr":
                    repr(
                        row[
                            "title"
                        ]
                    ),
            }
            for row in all_rows
            if (
                "\n"
                in row[
                    "title"
                ]
                or "\r"
                in row[
                    "title"
                ]
            )
        ]

        empty_body_rows = [
            {
                "reg_id":
                    row["reg_id"],
                "call_index":
                    row[
                        "call_index"
                    ],
                "title":
                    row["title"],
            }
            for row in all_rows
            if not row[
                "body_nonempty"
            ]
        ]

        max_title_length = max(
            (
                len(
                    row["title"]
                )
                for row in all_rows
            ),
            default=0,
        )

        full_checks = {
            "all_256_documents_planned":
                (
                    failed_docs
                    == []
                    and len(
                        post_doc_results
                    )
                    == EXPECTED_STAGE4_DOCS
                ),
            "total_page_operations_exact_5910":
                total_pages
                == EXPECTED_TOTAL_PAGES,
            "per_document_counts_and_stats_exact_vs_D4":
                per_doc_mismatches
                == [],
            "all_titles_end_with_own_reg_id":
                suffix_mismatches
                == [],
            "all_titles_crlf_free":
                crlf_mismatches
                == [],
            "zero_exact_space_wide_collisions":
                exact_collisions
                == {},
            "zero_nfc_casefold_space_wide_collisions":
                casefold_collisions
                == {},
            "all_bodies_nonempty":
                empty_body_rows
                == [],
            "max_title_length_matches_D4_candidate_262":
                max_title_length
                == 262,
        }

        for name, passed in full_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        evidence["full_stage4_post_patch_audit"] = {
            "checks":
                full_checks,
            "document_count":
                len(
                    chunked_files
                ),
            "total_page_operations":
                total_pages,
            "failed_documents":
                failed_docs,
            "per_document_mismatches":
                per_doc_mismatches,
            "suffix_mismatches":
                suffix_mismatches[:100],
            "crlf_mismatches":
                crlf_mismatches[:100],
            "exact_collision_group_count":
                len(
                    exact_collisions
                ),
            "casefold_collision_group_count":
                len(
                    casefold_collisions
                ),
            "empty_body_rows":
                empty_body_rows[:100],
            "max_title_length":
                max_title_length,
            "document_results":
                post_doc_results,
        }

        evidence["checks"][
            "full_stage4_post_patch_audit_green"
        ] = all(
            full_checks.values()
        )

        if not all(
            full_checks.values()
        ):
            raise RuntimeError(
                "Full Stage4 post-patch title audit failed"
            )

        print()
        print(
            "8. IMMUTABILITY / HARD NETWORK SEAL"
        )
        print("-" * 120)

        final_checks = {
            "production_byte_identical_during_D7":
                PRODUCTION.read_bytes()
                == production_before,
            "production_sha_exact":
                digest(
                    PRODUCTION
                )
                == EXPECTED_PRODUCTION_SHA256,
            "backup_byte_identical":
                BACKUP.read_bytes()
                == backup_before,
            "backup_sha_exact":
                digest(
                    BACKUP
                )
                == EXPECTED_PREPATCH_SHA256,
            "real_c4f_checkpoint_byte_identical":
                C4F_STATE.read_bytes()
                == state_before,
            "real_c4f_checkpoint_sha_exact":
                digest(
                    C4F_STATE
                )
                == EXPECTED_HASHES[
                    "tests_manual/test_p1_07c4f/real_publication_state.json"
                ],
            "stage4_sums_byte_identical":
                STAGE4_SUMS.read_bytes()
                == stage4_sums_before,
            "stage4_sums_sha_exact":
                digest(
                    STAGE4_SUMS
                )
                == EXPECTED_HASHES[
                    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt"
                ],
            "zero_http_attempts":
                network_attempts
                == [],
        }

        for name, passed in final_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        evidence["immutability"] = (
            final_checks
        )
        evidence["checks"][
            "immutability_and_zero_network_green"
        ] = all(
            final_checks.values()
        )

        all_green = all(
            value is True
            for value in evidence[
                "checks"
            ].values()
        )

        if not all_green:
            raise RuntimeError(
                "One or more final D7 certification checks are RED"
            )

        evidence["status"] = "GREEN"
        evidence["classification"] = (
            "DISTINCT_POST_PATCH_SPACE_UNIQUE_TITLE_BEHAVIORAL_GREEN"
        )
        evidence["decision"] = (
            "D6 is independently behaviorally certified locally. The patched "
            "production emits the full-Stage4-proven space-unique visible title "
            "contract on both legacy and control-plane paths while preserving "
            "historical operation identity and checkpoint restart behavior. "
            "The real partial C4F checkpoint remains unchanged."
        )

        print()
        print(
            "classification:",
            evidence[
                "classification"
            ],
        )

    except Exception as exc:
        evidence["status"] = "RED"
        evidence["classification"] = (
            "DISTINCT_POST_PATCH_SPACE_UNIQUE_TITLE_BEHAVIORAL_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D7 RED:",
            evidence["error"],
        )

    finally:
        requests.sessions.Session.request = (
            original_request
        )

        evidence["network_attempts"] = (
            network_attempts
        )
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
            "backup_sha256_final"
        ] = (
            digest(
                BACKUP
            )
            if BACKUP.is_file()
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

        write_json(
            OUTPUT_JSON,
            evidence,
        )

        print(
            "Evidence:",
            OUTPUT_JSON.relative_to(
                ROOT
            ),
        )
        print(
            "Evidence SHA256:",
            digest(
                OUTPUT_JSON
            ),
        )
        print(
            "Network attempts:",
            network_attempts,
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

    if evidence["status"] == "GREEN":
        print(
            "P1-07C4F-D7: GREEN — distinct post-patch local behavioral "
            "certification complete. Do NOT yet mutate or discard the real "
            "partial C4F checkpoint; real recovery/resume requires a separate "
            "explicitly designed gate."
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
