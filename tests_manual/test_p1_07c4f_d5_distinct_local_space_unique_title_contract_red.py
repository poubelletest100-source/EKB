"""
P1-07C4F-D5 — DISTINCT LOCAL SPACE-UNIQUE CONFLUENCE TITLE CONTRACT RED

Purpose
-------
Freeze a clean behavioral RED against the current production confluencer after
the real C4F diagnostics proved:

1. Confluence page titles collide at SPACE scope, not parent scope.
2. Confluence normalizes CR/LF newlines in titles to ordinary spaces.
3. Full sealed Stage4 audit: current titles collide, while

       normalize_newlines(title) + " — " + reg_id

   is unique across all 5,910 planned pages / 256 documents under both exact
   and NFC+casefold comparison.

This harness is LOCAL ONLY:
- all HTTP is blocked;
- no real Confluence mutation;
- no production mutation;
- no Stage4 mutation;
- the real partial C4F checkpoint is read-only and frozen.

Target product contract
-----------------------
For publish_regulation(reg_id=...):

VISIBLE CONFLUENCE TITLE:
    normalize_newlines(base_human_title) + " — " + reg_id

OPERATION IDENTITY:
    must remain backward-compatible:
    - structural operation keys retain the existing base-title identity;
    - source/article operation keys remain metadata.id-derived.

This separation is intentional:
    operation identity != visible Confluence title.

The target fixes SPACE-wide title uniqueness without changing metadata.id,
legal body content, hierarchy, page count, or publication stats.

Expected result on CURRENT production
-------------------------------------
Behavioral RED:
- exact legacy operation keys: PASS
- body/hierarchy/stats preservation: PASS
- target visible title suffix: FAIL
- target newline normalization: FAIL for regulation root
- exact target AIFMD visible titles: FAIL

Classification:
    CLEAN_PRODUCT_SPACE_UNIQUE_TITLE_CONTRACT_RED
"""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import importlib
import json
from pathlib import Path
import sys
from typing import Any
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"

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

STAGE4_SUMS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c1c"
    / "STAGE4_CHUNKED_SHA256SUMS.txt"
)

D2_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d2"
    / "runs"
    / "20260817T011554.421654Z_space_wide_title_collision_anatomy_v2.json"
)

D3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d3"
    / "runs"
    / "20260817T012013.028018Z_regulation_title_normalization_anatomy.json"
)

D4_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d4_full_stage4_space_unique_title_strategy_audit.py"
)

D4_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d4"
    / "runs"
    / "20260817T012313.336770Z_full_stage4_space_unique_title_strategy_audit.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d5"
)

REG_ID = "02011L0061-20260416"
ROOT_PAGE_ID = "2981890"

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "b055aaf523c34947aa4346800e70e215a4211ec15898babb4c60170496ed1ac7",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    "tests_manual/test_p1_07c4f_d2/runs/20260817T011554.421654Z_space_wide_title_collision_anatomy_v2.json":
        "330fc8be5e26969aa0510df1be4e508c433a102c10265ff3dc58559a41b157cd",
    "tests_manual/test_p1_07c4f_d3/runs/20260817T012013.028018Z_regulation_title_normalization_anatomy.json":
        "c76c8c25279b35eb3a444ce315068c6ac9ae5e7f99d1d42996922b07ca87e2a7",
    "tests_manual/test_p1_07c4f_d4_full_stage4_space_unique_title_strategy_audit.py":
        "791402c0522ff2df6977b1d170e7211b274e6be2ab7e3aacdc006961e79a8edc",
    "tests_manual/test_p1_07c4f_d4/runs/20260817T012313.336770Z_full_stage4_space_unique_title_strategy_audit.json":
        "b294ce5a40c97019ade7e602276a4d55f2d1fba13d8c6fb8a59ab7d6bc81a99e",
}

EXPECTED_D2_CLASSIFICATION = (
    "CONFLUENCE_SPACE_WIDE_ARTICLE_TITLE_COLLISION_CONFIRMED"
)

EXPECTED_D3_CLASSIFICATION = (
    "CONFLUENCE_REGULATION_TITLE_NEWLINE_TO_SPACE_NORMALIZATION_CONFIRMED"
)

EXPECTED_D4_CLASSIFICATION = (
    "FULL_STAGE4_SPACE_UNIQUE_REG_ID_SUFFIX_STRATEGY_GREEN"
)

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


def normalize_newlines(value: str) -> str:
    return (
        str(value)
        .replace("\r\n", " ")
        .replace("\r", " ")
        .replace("\n", " ")
    )


def target_title(base_title: str) -> str:
    return (
        normalize_newlines(base_title)
        + " — "
        + REG_ID
    )


class RecordingControlPlane:
    """
    Minimal interface-compatible control plane fake.

    It records the exact operation_key/title/body/parent_id surface emitted by
    publish_regulation, while returning the historical two-value result.
    """

    def __init__(self):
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
            f"d5-page-{self.counter}",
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
            "publish_regulation bypassed supplied control_plane"
        )


def exact_expected_operation_keys() -> list[str]:
    return [
        (
            "page:"
            + ROOT_PAGE_ID
            + ":"
            + RAW_REGULATION_TITLE
        ),
        (
            "page:d5-page-1:"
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


def exact_target_titles() -> list[str]:
    return [
        target_title(
            RAW_REGULATION_TITLE
        ),
        target_title(
            RAW_CHAPTER_TITLE
        ),
        target_title(
            ARTICLE_69A_TITLE
        ),
        target_title(
            ARTICLE_69_DASH_A_TITLE
        ),
    ]


def collision_key(value: str) -> str:
    return unicodedata.normalize(
        "NFC",
        str(value),
    ).casefold()


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D5 — DISTINCT LOCAL SPACE-UNIQUE CONFLUENCE TITLE CONTRACT RED"
    )
    print("=" * 120)

    run_id = datetime.now(
        timezone.utc
    ).strftime(
        "%Y%m%dT%H%M%S.%fZ"
    )

    evidence: dict[str, Any] = {
        "phase":
            "P1-07C4F-D5",
        "run_id":
            run_id,
        "status":
            "RUNNING",
        "classification":
            None,
        "checks":
            {},
        "target_checks":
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

    def block_http(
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
            "HTTP IS FORBIDDEN IN C4F-D5"
        )

    requests.sessions.Session.request = (
        block_http
    )

    try:
        print()
        print(
            "1. FROZEN REAL-RED / DIAGNOSTIC CHAIN"
        )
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
            passed = (
                actual == expected
            )

            frozen[relative] = {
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

        evidence["frozen"] = frozen
        evidence["checks"][
            "frozen_chain_green"
        ] = frozen_green

        if not frozen_green:
            raise RuntimeError(
                "Frozen C4F/D2/D3/D4 chain changed"
            )

        d2 = load_json(
            D2_V2_EVIDENCE
        )
        d3 = load_json(
            D3_EVIDENCE
        )
        d4 = load_json(
            D4_EVIDENCE
        )

        evidence_chain_green = (
            d2.get("status")
            == "DIAGNOSTIC_COMPLETE"
            and d2.get(
                "classification"
            )
            == EXPECTED_D2_CLASSIFICATION
            and d3.get("status")
            == "DIAGNOSTIC_COMPLETE"
            and d3.get(
                "classification"
            )
            == EXPECTED_D3_CLASSIFICATION
            and d4.get("status")
            == "GREEN"
            and d4.get(
                "classification"
            )
            == EXPECTED_D4_CLASSIFICATION
            and (
                d4.get(
                    "candidate_audit"
                )
                or {}
            ).get(
                "exact_group_count"
            )
            == 0
            and (
                d4.get(
                    "candidate_audit"
                )
                or {}
            ).get(
                "casefold_group_count"
            )
            == 0
            and d4.get(
                "network_attempts"
            )
            == []
        )

        evidence["checks"][
            "diagnostic_chain_semantically_green"
        ] = evidence_chain_green

        print(
            "D2/D3/D4 semantic chain:",
            "PASS"
            if evidence_chain_green
            else "FAIL",
        )

        if not evidence_chain_green:
            raise RuntimeError(
                "D2/D3/D4 semantic gate failed"
            )

        state_before = (
            C4F_STATE.read_bytes()
        )
        production_before = (
            PRODUCTION.read_bytes()
        )
        stage4_sums_before = (
            STAGE4_SUMS.read_bytes()
        )

        print()
        print(
            "2. CURRENT PRODUCTION PUBLICATION SURFACE"
        )
        print("-" * 120)

        module = importlib.import_module(
            "modules.confluencer"
        )
        publish_regulation = getattr(
            module,
            "publish_regulation",
        )

        cp = RecordingControlPlane()
        bypass = BypassSentinel()

        result = publish_regulation(
            reg_id=REG_ID,
            json_chunked_path=C4F_SUBSET,
            client=bypass,
            root_page_id=ROOT_PAGE_ID,
            control_plane=cp,
        )

        calls = cp.calls

        surface_shape_green = (
            result
            == {
                "created": 4,
                "updated": 0,
                "failed": 0,
            }
            and len(calls)
            == 4
            and bypass.calls
            == []
        )

        evidence["checks"][
            "current_surface_four_operations"
        ] = surface_shape_green

        print(
            "result:",
            result,
        )
        print(
            "control-plane calls:",
            len(calls),
        )
        print(
            "bypass calls:",
            bypass.calls,
        )

        if not surface_shape_green:
            raise RuntimeError(
                "Current publication surface is not the frozen four-operation AIFMD shape"
            )

        actual_keys = [
            row["operation_key"]
            for row in calls
        ]
        expected_keys = (
            exact_expected_operation_keys()
        )

        keys_preserved = (
            actual_keys
            == expected_keys
        )

        evidence["checks"][
            "legacy_operation_keys_exact"
        ] = keys_preserved

        print(
            "legacy operation keys exact:",
            "PASS"
            if keys_preserved
            else "FAIL",
        )

        if not keys_preserved:
            raise RuntimeError(
                "Operation identity baseline changed before title-contract patch"
            )

        actual_titles = [
            row["title"]
            for row in calls
        ]
        target_titles = (
            exact_target_titles()
        )

        print()
        print(
            "3. TARGET VISIBLE CONFLUENCE TITLE CONTRACT"
        )
        print("-" * 120)

        suffix = (
            " — "
            + REG_ID
        )

        all_suffixed = all(
            title.endswith(
                suffix
            )
            for title
            in actual_titles
        )

        all_no_newlines = all(
            "\n" not in title
            and "\r" not in title
            for title
            in actual_titles
        )

        exact_target = (
            actual_titles
            == target_titles
        )

        target_unique_exact = (
            len(set(target_titles))
            == len(target_titles)
        )

        target_unique_casefold = (
            len(
                {
                    collision_key(
                        title
                    )
                    for title
                    in target_titles
                }
            )
            == len(target_titles)
        )

        historical_article_titles_absent = (
            ARTICLE_69A_TITLE
            not in actual_titles
            and ARTICLE_69_DASH_A_TITLE
            not in actual_titles
        )

        evidence["target_checks"][
            "all_visible_titles_end_with_reg_id_suffix"
        ] = all_suffixed
        evidence["target_checks"][
            "all_visible_titles_have_no_cr_lf"
        ] = all_no_newlines
        evidence["target_checks"][
            "exact_four_target_titles"
        ] = exact_target
        evidence["target_checks"][
            "target_titles_unique_exact"
        ] = target_unique_exact
        evidence["target_checks"][
            "target_titles_unique_nfc_casefold"
        ] = target_unique_casefold
        evidence["target_checks"][
            "legacy_unsuffixed_article_titles_not_emitted"
        ] = historical_article_titles_absent

        print(
            "all visible titles suffixed:",
            "PASS"
            if all_suffixed
            else "FAIL",
        )
        print(
            "all visible titles CR/LF-free:",
            "PASS"
            if all_no_newlines
            else "FAIL",
        )
        print(
            "exact four target titles:",
            "PASS"
            if exact_target
            else "FAIL",
        )
        print(
            "target exact uniqueness:",
            "PASS"
            if target_unique_exact
            else "FAIL",
        )
        print(
            "target NFC+casefold uniqueness:",
            "PASS"
            if target_unique_casefold
            else "FAIL",
        )
        print(
            "legacy unsuffixed Article titles absent:",
            "PASS"
            if historical_article_titles_absent
            else "FAIL",
        )

        for index, (
            actual,
            target,
        ) in enumerate(
            zip(
                actual_titles,
                target_titles,
            ),
            start=1,
        ):
            print(
                f"call {index} actual repr:",
                repr(actual),
            )
            print(
                f"call {index} target repr:",
                repr(target),
            )

        print()
        print(
            "4. NON-TITLE BEHAVIOR PRESERVATION"
        )
        print("-" * 120)

        article_source_keys = {
            row["operation_key"]
            for row in calls
            if row[
                "operation_key"
            ].startswith(
                "source:"
            )
        }

        source_keys_green = (
            article_source_keys
            == {
                "source:"
                + SOURCE_69A,
                "source:"
                + SOURCE_69_DASH_A,
            }
        )

        hierarchy_green = (
            calls[0]["parent_id"]
            == ROOT_PAGE_ID
            and calls[1][
                "parent_id"
            ]
            == "d5-page-1"
            and calls[2][
                "parent_id"
            ]
            == "d5-page-2"
            and calls[3][
                "parent_id"
            ]
            == "d5-page-2"
        )

        bodies_nonempty = all(
            bool(
                row["body"]
            )
            for row in calls
        )

        evidence["checks"][
            "metadata_id_source_operation_keys_exact"
        ] = source_keys_green
        evidence["checks"][
            "hierarchy_surface_preserved"
        ] = hierarchy_green
        evidence["checks"][
            "all_bodies_nonempty"
        ] = bodies_nonempty
        evidence["checks"][
            "publication_stats_preserved"
        ] = (
            result
            == {
                "created": 4,
                "updated": 0,
                "failed": 0,
            }
        )

        for name in [
            "metadata_id_source_operation_keys_exact",
            "hierarchy_surface_preserved",
            "all_bodies_nonempty",
            "publication_stats_preserved",
        ]:
            print(
                name + ":",
                "PASS"
                if evidence[
                    "checks"
                ][name]
                else "FAIL",
            )

        non_title_green = all(
            evidence["checks"][name]
            for name in [
                "legacy_operation_keys_exact",
                "metadata_id_source_operation_keys_exact",
                "hierarchy_surface_preserved",
                "all_bodies_nonempty",
                "publication_stats_preserved",
            ]
        )

        target_behavior_green = all(
            evidence[
                "target_checks"
            ].values()
        )

        print()
        print(
            "5. IMMUTABILITY / NETWORK SEAL"
        )
        print("-" * 120)

        state_unchanged = (
            C4F_STATE.read_bytes()
            == state_before
        )
        production_unchanged = (
            PRODUCTION.read_bytes()
            == production_before
        )
        stage4_unchanged = (
            STAGE4_SUMS.read_bytes()
            == stage4_sums_before
        )
        network_zero = (
            network_attempts == []
        )

        evidence["checks"][
            "c4f_checkpoint_byte_identical"
        ] = state_unchanged
        evidence["checks"][
            "production_byte_identical"
        ] = production_unchanged
        evidence["checks"][
            "stage4_seal_byte_identical"
        ] = stage4_unchanged
        evidence["checks"][
            "zero_http_attempts"
        ] = network_zero

        print(
            "checkpoint unchanged:",
            "PASS"
            if state_unchanged
            else "FAIL",
        )
        print(
            "production unchanged:",
            "PASS"
            if production_unchanged
            else "FAIL",
        )
        print(
            "Stage4 seal unchanged:",
            "PASS"
            if stage4_unchanged
            else "FAIL",
        )
        print(
            "zero HTTP:",
            "PASS"
            if network_zero
            else "FAIL",
        )

        historical_current_behavior_confirmed = (
            actual_titles
            == [
                RAW_REGULATION_TITLE,
                RAW_CHAPTER_TITLE,
                ARTICLE_69A_TITLE,
                ARTICLE_69_DASH_A_TITLE,
            ]
        )

        evidence["checks"][
            "current_legacy_unsuffixed_behavior_confirmed"
        ] = historical_current_behavior_confirmed

        if (
            frozen_green
            and evidence_chain_green
            and non_title_green
            and state_unchanged
            and production_unchanged
            and stage4_unchanged
            and network_zero
            and historical_current_behavior_confirmed
            and not target_behavior_green
        ):
            evidence["status"] = "RED"
            evidence["classification"] = (
                "CLEAN_PRODUCT_SPACE_UNIQUE_TITLE_CONTRACT_RED"
            )
            evidence["decision"] = (
                "Current production preserves operation identity, hierarchy, bodies, "
                "and stats, but does not emit the full-Stage4-proven space-unique "
                "Confluence visible-title contract. A guarded production patch may "
                "now target visible title rendering only, keeping operation keys and "
                "metadata.id identity stable."
            )

        elif target_behavior_green:
            evidence["status"] = "GREEN"
            evidence["classification"] = (
                "SPACE_UNIQUE_TITLE_CONTRACT_ALREADY_GREEN"
            )
            evidence["decision"] = (
                "Target behavior is already present; do not patch."
            )

        else:
            evidence["status"] = (
                "HARNESS_RED"
            )
            evidence["classification"] = (
                "C4F_D5_NON_TARGET_PRECONDITION_RED"
            )
            evidence["decision"] = (
                "Do not patch. A non-title invariant or frozen precondition failed."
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
        evidence["status"] = (
            "HARNESS_RED"
        )
        evidence["classification"] = (
            "C4F_D5_HARNESS_OR_PRECONDITION_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D5 HARNESS RED:",
            evidence["error"],
        )

    finally:
        requests.sessions.Session.request = (
            original_request
        )

        evidence["network_attempts"] = (
            network_attempts
        )
        evidence["state_sha256_final"] = (
            digest(C4F_STATE)
            if C4F_STATE.is_file()
            else None
        )
        evidence[
            "production_sha256_final"
        ] = (
            digest(PRODUCTION)
            if PRODUCTION.is_file()
            else None
        )
        evidence[
            "stage4_sums_sha256_final"
        ] = (
            digest(STAGE4_SUMS)
            if STAGE4_SUMS.is_file()
            else None
        )
        evidence["finished_at_utc"] = (
            datetime.now(
                timezone.utc
            ).isoformat()
        )

        OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        evidence_path = (
            OUTPUT_DIR
            / (
                run_id
                + "_distinct_local_space_unique_title_contract_red.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite D5 evidence"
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
            digest(
                evidence_path
            ),
        )
        print(
            "Network attempts:",
            network_attempts,
        )
        print(
            "C4F state SHA256:",
            (
                digest(C4F_STATE)
                if C4F_STATE.is_file()
                else None
            ),
        )
        print(
            "Production SHA256:",
            (
                digest(PRODUCTION)
                if PRODUCTION.is_file()
                else None
            ),
        )

    return (
        0
        if evidence["classification"]
        in {
            "CLEAN_PRODUCT_SPACE_UNIQUE_TITLE_CONTRACT_RED",
            "SPACE_UNIQUE_TITLE_CONTRACT_ALREADY_GREEN",
        }
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
