"""
P1-07C4F-D9-D2 — DISTINCT CLEAN PRODUCT RED FOR CONFLUENCE <=255 TITLE CONTRACT

Purpose
-------
D9-D1 proved:
- current production emits 80/5910 Confluence visible titles >255;
- maximum current length = 262;
- the proposed ellipsis-cap strategy is collision-free over all 5910 pages.

D9-D2 is the DISTINCT clean PRODUCT RED required before patching production.

It freezes D9-D1 and independently asserts the TARGET production contract:

    _confluence_visible_title(base_title, reg_id)

must:
1. normalize CR/LF to spaces;
2. append exact suffix " — <reg_id>";
3. return len(title) <= 255;
4. if truncation is required, preserve the full suffix and use one visible
   ellipsis "…" immediately before the suffix;
5. preserve current outputs byte-for-byte whenever they are already <=255.

The harness uses REAL current production over the sealed 256-document Stage4
corpus through the REAL publish_regulation() function and an in-memory recording
control plane.

Expected CURRENT production result:
- frozen chain GREEN;
- 5910 page operations;
- exactly 80 overlength current titles;
- max current title length 262;
- target <=255 contract FAILS;
- non-title identity/body/hierarchy/statistics preservation checks PASS;
- zero HTTP;
- production/checkpoint/Stage4/D9 evidence immutable.

Expected classification:
    CLEAN_PRODUCT_CONFLUENCE_255_TITLE_CONTRACT_RED

This harness writes evidence only. It never patches production.
"""

from __future__ import annotations

from collections import defaultdict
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

C4F_STATE_D9_BACKUP = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json.p1_07c4f_d9_pre_recovery.bak"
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

D9_D1_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d1_local_title_length_root_cause_and_255_cap_strategy_audit.py"
)

D9_D1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d1"
    / "local_title_length_root_cause_and_255_cap_strategy_audit.json"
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

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d2"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "distinct_clean_product_confluence_255_title_contract_red.json"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c4f/real_publication_state.json.p1_07c4f_d9_pre_recovery.bak":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    "tests_manual/test_p1_07c4f_d9_d1_local_title_length_root_cause_and_255_cap_strategy_audit.py":
        "f5810993ee601c501b552b26c3d89dbb1d7407e543fbcb2baa45135c44ea45ac",
    "tests_manual/test_p1_07c4f_d9_d1/local_title_length_root_cause_and_255_cap_strategy_audit.json":
        "516a7cabe72b7570baeed01b936cd031074e1a0b4dbbc34cd37ccc987a0f7f83",
    "tests_manual/test_p1_07c4f_d9/runs/20260817T014745.255280Z_guarded_real_partial_c4f_recovery.json":
        "d77b0994aa01cf1dc0365d9c2f468521a467be2b4bfe0e65293430aa2a3d958b",
    "tests_manual/test_p1_07c4f_d9/real_recovery_journal.json":
        "3393e3c1c1e66a992ef425b101c6291b6bcba4c4d252c56c1fd14158dc017437",
}

EXPECTED_DOCS = 256
EXPECTED_OPS = 5910
EXPECTED_OVERLENGTH = 80
EXPECTED_MAX_CURRENT = 262
MAX_TITLE_LENGTH = 255

AIFMD_REG_ID = "02011L0061-20260416"


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    if path.exists():
        raise RuntimeError(
            "Refusing to overwrite immutable D9-D2 evidence: " + str(path)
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


def candidate_title(current_title: str, reg_id: str) -> str:
    current_title = str(current_title)
    suffix = " — " + str(reg_id)

    if not current_title.endswith(suffix):
        raise ValueError(
            "Current visible title is missing exact suffix: " + repr(current_title)
        )

    if len(current_title) <= MAX_TITLE_LENGTH:
        return current_title

    base = current_title[:-len(suffix)]
    room = MAX_TITLE_LENGTH - len(suffix) - 1

    if room <= 0:
        raise ValueError("Suffix leaves no room for title")

    return base[:room].rstrip() + "…" + suffix


class RecordingControlPlane:
    def __init__(self, reg_id: str, rows: list[dict[str, Any]]):
        self.reg_id = str(reg_id)
        self.rows = rows
        self.calls = []
        self.counter = 0

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1
        page_id = f"d9d2-{self.reg_id}-{self.counter}"

        row = {
            "reg_id": self.reg_id,
            "call_index": self.counter,
            "operation_key": str(operation_key),
            "title": str(title),
            "body": str(body),
            "parent_id": str(parent_id),
            "page_id": page_id,
        }

        self.calls.append(row)
        self.rows.append(row)

        return (page_id, "created")


class BypassSentinel:
    def __init__(self):
        self.calls = []

    def create_or_update_page(self, *args, **kwargs):
        self.calls.append(
            {
                "args": [repr(x) for x in args],
                "kwargs": {str(k): repr(v) for k, v in kwargs.items()},
            }
        )
        raise AssertionError(
            "publish_regulation bypassed supplied recording control plane"
        )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D9-D2 — DISTINCT CLEAN PRODUCT RED FOR CONFLUENCE <=255 TITLE CONTRACT"
    )
    print("=" * 120)

    evidence: dict[str, Any] = {
        "phase": "P1-07C4F-D9-D2",
        "status": "RUNNING",
        "classification": None,
        "checks": {},
        "network_attempts": [],
        "error": None,
    }

    import requests

    original_request = requests.sessions.Session.request
    network_attempts = []

    def block_http(session, method, url, *args, **kwargs):
        network_attempts.append(
            {
                "method": str(method).upper(),
                "url": str(url).split("?", 1)[0],
            }
        )
        raise AssertionError("HTTP IS FORBIDDEN IN D9-D2")

    requests.sessions.Session.request = block_http

    protected_before = {
        "production": PRODUCTION.read_bytes(),
        "state": C4F_STATE.read_bytes(),
        "state_backup": C4F_STATE_D9_BACKUP.read_bytes(),
        "stage4": STAGE4_SUMS.read_bytes(),
        "d9_d1_evidence": D9_D1_EVIDENCE.read_bytes(),
        "d9_evidence": D9_EVIDENCE.read_bytes(),
        "d9_journal": D9_JOURNAL.read_bytes(),
    }

    try:
        print()
        print("1. FROZEN D9-D1 / D9 RED CHAIN")
        print("-" * 120)

        frozen_green = True
        frozen = {}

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

        evidence["frozen"] = frozen
        evidence["checks"]["frozen_chain_green"] = frozen_green

        if not frozen_green:
            raise RuntimeError("Frozen D9-D1/D9 chain changed")

        d1 = load_json(D9_D1_EVIDENCE)
        d9 = load_json(D9_EVIDENCE)

        semantic_checks = {
            "D9_D1_GREEN":
                (
                    d1.get("status") == "GREEN"
                    and d1.get("classification")
                    == (
                        "CURRENT_262_TITLE_PRODUCT_RED_AND_255_ELLIPSIS_CAP_STRATEGY_GREEN"
                    )
                ),
            "D9_D1_overlength_80":
                (
                    (
                        d1.get("current_title_length_audit")
                        or {}
                    ).get("over_255_count")
                    == EXPECTED_OVERLENGTH
                ),
            "D9_D1_current_max_262":
                (
                    (
                        d1.get("current_title_length_audit")
                        or {}
                    ).get("max_length")
                    == EXPECTED_MAX_CURRENT
                ),
            "D9_D1_candidate_green":
                (
                    (
                        d1.get("checks")
                        or {}
                    ).get("candidate_255_cap_strategy_green")
                    is True
                ),
            "D9_historical_RED_preserved":
                (
                    d9.get("status") == "RED"
                    and d9.get("classification")
                    == "GUARDED_REAL_PARTIAL_C4F_RECOVERY_RED"
                    and d9.get("c4f_state_sha256_final")
                    == EXPECTED_HASHES[
                        "tests_manual/test_p1_07c4f/real_publication_state.json"
                    ]
                ),
        }

        for name, passed in semantic_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        evidence["semantic_chain"] = semantic_checks
        evidence["checks"]["semantic_chain_green"] = all(
            semantic_checks.values()
        )

        if not all(semantic_checks.values()):
            raise RuntimeError("D9-D1/D9 semantic chain failed")

        print()
        print("2. CURRENT PRODUCTION API CONTRACT")
        print("-" * 120)

        confluencer = importlib.import_module("modules.confluencer")
        visible_fn = getattr(
            confluencer,
            "_confluence_visible_title",
            None,
        )
        publish_regulation = getattr(
            confluencer,
            "publish_regulation",
            None,
        )

        api_checks = {
            "visible_title_helper_exists": callable(visible_fn),
            "publish_regulation_exists": callable(publish_regulation),
        }

        if callable(visible_fn):
            api_checks["short_title_preserved_exact"] = (
                visible_fn("Article 1", "REG")
                == "Article 1 — REG"
            )

            api_checks["newlines_normalized"] = (
                visible_fn("A\r\nB\nC", "REG")
                == "A B C — REG"
            )

        for name, passed in api_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(api_checks.values()):
            raise RuntimeError("Current production API contract unexpectedly changed")

        evidence["api_contract"] = api_checks

        print()
        print("3. FULL 256-DOCUMENT / 5910-PAGE CURRENT PRODUCTION AUDIT")
        print("-" * 120)

        chunked_files = sorted(
            STAGE4_ROOT.glob(
                "*/json/*_chunked.json"
            )
        )

        reg_ids = [
            p.parents[1].name
            for p in chunked_files
        ]

        if not (
            len(chunked_files) == EXPECTED_DOCS
            and len(set(reg_ids)) == EXPECTED_DOCS
        ):
            raise RuntimeError(
                "Sealed Stage4 discovery changed"
            )

        rows: list[dict[str, Any]] = []
        doc_results = []
        failed_docs = []
        bypass_rows = []

        for index, path in enumerate(
            chunked_files,
            start=1,
        ):
            reg_id = path.parents[1].name
            cp = RecordingControlPlane(
                reg_id,
                rows,
            )
            bypass = BypassSentinel()

            try:
                result = publish_regulation(
                    reg_id=reg_id,
                    json_chunked_path=path,
                    client=bypass,
                    root_page_id="d9d2-root:" + reg_id,
                    control_plane=cp,
                )
            except Exception as exc:
                failed_docs.append(
                    {
                        "reg_id": reg_id,
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                )
                continue

            bypass_rows.extend(bypass.calls)

            doc_results.append(
                {
                    "reg_id": reg_id,
                    "call_count": len(cp.calls),
                    "result": result,
                }
            )

            if index % 25 == 0 or index == len(chunked_files):
                print(
                    f"audited {index}/{len(chunked_files)}; "
                    f"page operations={len(rows)}"
                )

        basic_checks = {
            "all_256_documents_planned":
                (
                    failed_docs == []
                    and len(doc_results) == EXPECTED_DOCS
                ),
            "exact_5910_page_operations":
                len(rows) == EXPECTED_OPS,
            "bypass_zero":
                bypass_rows == [],
            "all_bodies_nonempty":
                all(bool(row["body"]) for row in rows),
        }

        for name, passed in basic_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(basic_checks.values()):
            raise RuntimeError(
                "Full current production audit basic invariants failed"
            )

        overlength_rows = [
            {
                "reg_id": row["reg_id"],
                "operation_key": row["operation_key"],
                "length": len(row["title"]),
                "title": row["title"],
            }
            for row in rows
            if len(row["title"]) > MAX_TITLE_LENGTH
        ]

        current_max = max(
            (
                len(row["title"])
                for row in rows
            ),
            default=0,
        )

        current_contract_checks = {
            "exact_80_overlength":
                len(overlength_rows) == EXPECTED_OVERLENGTH,
            "max_exact_262":
                current_max == EXPECTED_MAX_CURRENT,
            "all_titles_crlf_free":
                all(
                    "\r" not in row["title"]
                    and "\n" not in row["title"]
                    for row in rows
                ),
            "all_titles_have_reg_id_suffix":
                all(
                    row["title"].endswith(
                        " — " + row["reg_id"]
                    )
                    for row in rows
                ),
            "TARGET_all_titles_255_or_less":
                all(
                    len(row["title"]) <= MAX_TITLE_LENGTH
                    for row in rows
                ),
        }

        print()
        print("CURRENT/TARGET title checks:")
        for name, passed in current_contract_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        # Clean PRODUCT RED requires the current <=255 target to fail,
        # while all other current title invariants remain GREEN.
        clean_red = (
            current_contract_checks["exact_80_overlength"]
            and current_contract_checks["max_exact_262"]
            and current_contract_checks["all_titles_crlf_free"]
            and current_contract_checks["all_titles_have_reg_id_suffix"]
            and not current_contract_checks["TARGET_all_titles_255_or_less"]
        )

        if not clean_red:
            raise RuntimeError(
                "Expected clean <=255 PRODUCT RED was not reproduced exactly"
            )

        evidence["full_current_audit"] = {
            "basic_checks": basic_checks,
            "title_checks": current_contract_checks,
            "overlength_count": len(overlength_rows),
            "max_title_length": current_max,
            "overlength_rows": overlength_rows,
            "document_results": doc_results,
        }

        evidence["checks"][
            "clean_current_255_contract_red_reproduced"
        ] = True

        print()
        print("4. TARGET STRATEGY ORACLE / NON-TITLE PRESERVATION")
        print("-" * 120)

        candidate_rows = []

        for row in rows:
            candidate = candidate_title(
                row["title"],
                row["reg_id"],
            )

            candidate_rows.append(
                {
                    **row,
                    "candidate_title": candidate,
                    "changed": candidate != row["title"],
                }
            )

        exact_groups = defaultdict(list)
        fold_groups = defaultdict(list)

        for row in candidate_rows:
            exact_groups[
                row["candidate_title"]
            ].append(row)

            fold_groups[
                unicodedata.normalize(
                    "NFC",
                    row["candidate_title"],
                ).casefold()
            ].append(row)

        exact_collisions = {
            key: vals
            for key, vals in exact_groups.items()
            if len(vals) > 1
        }

        fold_collisions = {
            key: vals
            for key, vals in fold_groups.items()
            if len(vals) > 1
        }

        preservation_checks = {
            "candidate_exact_5910":
                len(candidate_rows) == EXPECTED_OPS,
            "candidate_changed_exact_80":
                sum(
                    1
                    for row in candidate_rows
                    if row["changed"]
                )
                == EXPECTED_OVERLENGTH,
            "candidate_all_255_or_less":
                all(
                    len(row["candidate_title"]) <= MAX_TITLE_LENGTH
                    for row in candidate_rows
                ),
            "candidate_max_exact_255":
                max(
                    len(row["candidate_title"])
                    for row in candidate_rows
                )
                == 255,
            "candidate_zero_exact_collisions":
                exact_collisions == {},
            "candidate_zero_nfc_casefold_collisions":
                fold_collisions == {},
            "operation_keys_exactly_preserved":
                [
                    row["operation_key"]
                    for row in candidate_rows
                ]
                == [
                    row["operation_key"]
                    for row in rows
                ],
            "parents_exactly_preserved":
                [
                    row["parent_id"]
                    for row in candidate_rows
                ]
                == [
                    row["parent_id"]
                    for row in rows
                ],
            "bodies_exactly_preserved":
                [
                    row["body"]
                    for row in candidate_rows
                ]
                == [
                    row["body"]
                    for row in rows
                ],
            "all_unchanged_current_titles_remain_byte_exact":
                all(
                    (
                        row["candidate_title"] == row["title"]
                    )
                    for row in candidate_rows
                    if len(row["title"]) <= MAX_TITLE_LENGTH
                ),
            "all_changed_titles_use_ellipsis_and_full_suffix":
                all(
                    (
                        "… — " + row["reg_id"]
                    )
                    in row["candidate_title"]
                    and row["candidate_title"].endswith(
                        " — " + row["reg_id"]
                    )
                    for row in candidate_rows
                    if row["changed"]
                ),
        }

        for name, passed in preservation_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(preservation_checks.values()):
            raise RuntimeError(
                "Target 255-cap preservation oracle failed"
            )

        evidence["target_oracle"] = {
            "checks": preservation_checks,
            "changed_count": sum(
                1
                for row in candidate_rows
                if row["changed"]
            ),
            "max_candidate_length": max(
                len(row["candidate_title"])
                for row in candidate_rows
            ),
            "exact_collision_group_count": len(exact_collisions),
            "nfc_casefold_collision_group_count": len(fold_collisions),
        }

        evidence["checks"][
            "target_255_cap_preservation_oracle_green"
        ] = True

        print()
        print("5. IMMUTABILITY / ZERO NETWORK")
        print("-" * 120)

        final_checks = {
            "production_byte_identical":
                PRODUCTION.read_bytes()
                == protected_before["production"],
            "checkpoint_byte_identical":
                C4F_STATE.read_bytes()
                == protected_before["state"],
            "d9_state_backup_byte_identical":
                C4F_STATE_D9_BACKUP.read_bytes()
                == protected_before["state_backup"],
            "stage4_byte_identical":
                STAGE4_SUMS.read_bytes()
                == protected_before["stage4"],
            "d9_d1_evidence_byte_identical":
                D9_D1_EVIDENCE.read_bytes()
                == protected_before["d9_d1_evidence"],
            "d9_evidence_byte_identical":
                D9_EVIDENCE.read_bytes()
                == protected_before["d9_evidence"],
            "d9_journal_byte_identical":
                D9_JOURNAL.read_bytes()
                == protected_before["d9_journal"],
            "zero_http_attempts":
                network_attempts == [],
        }

        for name, passed in final_checks.items():
            print(name + ":", "PASS" if passed else "FAIL")

        if not all(final_checks.values()):
            raise RuntimeError(
                "Immutability/network seal failed"
            )

        evidence["immutability"] = final_checks
        evidence["checks"][
            "immutability_zero_network_green"
        ] = True

        if not all(
            value is True
            for value in evidence["checks"].values()
        ):
            raise RuntimeError(
                "One or more final D9-D2 checks are not GREEN"
            )

        evidence["status"] = "RED"
        evidence["classification"] = (
            "CLEAN_PRODUCT_CONFLUENCE_255_TITLE_CONTRACT_RED"
        )
        evidence["decision"] = (
            "A guarded production patch may now target only "
            "_confluence_visible_title() so that overlength visible titles are "
            "capped at 255 with an explicit ellipsis before the unchanged full "
            "reg_id suffix. Operation keys, bodies, hierarchy, publication "
            "counts and all already-valid <=255 titles must remain unchanged."
        )

        print()
        print(
            "classification:",
            evidence["classification"],
        )
        print(
            "decision:",
            evidence["decision"],
        )

    except Exception as exc:
        evidence["status"] = "HARNESS_RED"
        evidence["classification"] = (
            "D9_D2_HARNESS_OR_ORACLE_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D9-D2 HARNESS RED:",
            evidence["error"],
        )

    finally:
        requests.sessions.Session.request = original_request

        evidence["network_attempts"] = network_attempts
        evidence["production_sha256_final"] = (
            digest(PRODUCTION)
            if PRODUCTION.is_file()
            else None
        )
        evidence["c4f_state_sha256_final"] = (
            digest(C4F_STATE)
            if C4F_STATE.is_file()
            else None
        )
        evidence["stage4_sums_sha256_final"] = (
            digest(STAGE4_SUMS)
            if STAGE4_SUMS.is_file()
            else None
        )

        write_json(
            OUTPUT_JSON,
            evidence,
        )

        print()
        print(
            "Evidence:",
            OUTPUT_JSON.relative_to(ROOT),
        )
        print(
            "Evidence SHA256:",
            digest(OUTPUT_JSON),
        )
        print(
            "Network attempts:",
            network_attempts,
        )
        print(
            "Production SHA256:",
            evidence["production_sha256_final"],
        )
        print(
            "C4F state SHA256:",
            evidence["c4f_state_sha256_final"],
        )
        print(
            "Stage4 sums SHA256:",
            evidence["stage4_sums_sha256_final"],
        )

    # Intentional exit 0 for the expected PRODUCT RED classification.
    return (
        0
        if evidence["classification"]
        == "CLEAN_PRODUCT_CONFLUENCE_255_TITLE_CONTRACT_RED"
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
