"""
P1-07C4F-D9-D1 — LOCAL CONFLUENCE TITLE-LENGTH ROOT-CAUSE + 255-CAP STRATEGY AUDIT

Purpose
-------
D9 failed on the FIRST real PUT for page 3047427 with HTTP 400, before:
- any checkpoint migration;
- any Article creation;
- any production/Stage4 mutation.

The D9 target title for page 3047427 is 262 characters.

Atlassian currently documents a Confluence page-title limit of 255 characters
(see external forensic conclusion; this harness itself performs ZERO network).

This harness therefore tests the PRODUCT title-rendering contract over the full
sealed Stage4 corpus using the REAL current production publish_regulation():

CURRENT:
    normalize_newlines(base_title) + " — " + reg_id

CANDIDATE:
    suffix = " — " + reg_id
    if len(current_visible_title) <= 255:
        unchanged
    else:
        room = 255 - len(suffix) - 1
        base_title[:room].rstrip() + "…" + suffix

The ellipsis makes truncation explicit while preserving the full reg_id suffix.

Checks
------
1. Freeze D7 GREEN, D8 GREEN, D9 RED, journal, production, checkpoint, backup,
   and Stage4 hashes.
2. Block ALL HTTP.
3. Invoke REAL production publish_regulation() through an in-memory recording
   control plane for all 256 sealed Stage4 documents.
4. Require exactly 5,910 planned page operations.
5. Prove the current strategy is RED because at least one emitted title is >255
   and the real D9 regulation target is exactly 262.
6. Audit the candidate 255-cap strategy:
   - every title <=255;
   - every title CR/LF-free;
   - every title still ends in " — <reg_id>";
   - zero exact collisions across the whole space;
   - zero NFC+casefold collisions;
   - zero intra-document exact collisions;
   - zero intra-document NFC+casefold collisions;
   - unchanged operation_key set/order;
   - unchanged page operation count;
   - AIFMD two Article titles unchanged;
   - AIFMD regulation target becomes exactly 255.
7. Prove production/checkpoint/backup/Stage4 are byte-identical and HTTP=0.

Expected classification:
    CURRENT_262_TITLE_PRODUCT_RED_AND_255_ELLIPSIS_CAP_STRATEGY_GREEN

This is NOT a production patch and NOT permission for another real PUT.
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

PRODUCTION_BACKUP = (
    ROOT
    / "modules"
    / "confluencer.py.p1_07c4f_d6_pre_patch.bak"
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

D7_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d7"
    / "distinct_post_patch_space_unique_title_behavioral_green.json"
)

D8_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d8"
    / "runs"
    / "20260817T014027.614371Z_real_partial_c4f_recovery_eligibility.json"
)

D9_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_guarded_real_partial_c4f_recovery.py"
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
    / "test_p1_07c4f_d9_d1"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "local_title_length_root_cause_and_255_cap_strategy_audit.json"
)

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952",
    "modules/confluencer.py.p1_07c4f_d6_pre_patch.bak":
        "b055aaf523c34947aa4346800e70e215a4211ec15898babb4c60170496ed1ac7",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c4f/real_publication_state.json.p1_07c4f_d9_pre_recovery.bak":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    "tests_manual/test_p1_07c4f_d7/distinct_post_patch_space_unique_title_behavioral_green.json":
        "9ba5d436d3a319ba900fc66398ab5565a62115c89338561ca3773d6050e7ac56",
    "tests_manual/test_p1_07c4f_d8/runs/20260817T014027.614371Z_real_partial_c4f_recovery_eligibility.json":
        "c2f1dfad4e61c7bb419498e18dcb19cd9b9496baefb660d2c4ad49f2483d9327",
    "tests_manual/test_p1_07c4f_d9_guarded_real_partial_c4f_recovery.py":
        "a8e6dabbe143bb068361e4faf5fe73a72f4ccedce03e5f7d114ee9dcbf11cfd7",
    "tests_manual/test_p1_07c4f_d9/runs/20260817T014745.255280Z_guarded_real_partial_c4f_recovery.json":
        "d77b0994aa01cf1dc0365d9c2f468521a467be2b4bfe0e65293430aa2a3d958b",
    "tests_manual/test_p1_07c4f_d9/real_recovery_journal.json":
        "3393e3c1c1e66a992ef425b101c6291b6bcba4c4d252c56c1fd14158dc017437",
}

EXPECTED_DOCS = 256
EXPECTED_PAGE_OPS = 5910
MAX_TITLE_LENGTH = 255

AIFMD_REG_ID = "02011L0061-20260416"

AIFMD_ARTICLE_69A = (
    "Article 69a : Assessment of the passport regime"
)

AIFMD_ARTICLE_69_DASH_A = (
    "Article 69-a : Other review"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def write_json(
    path: Path,
    payload: Any,
) -> None:
    if path.exists():
        raise RuntimeError(
            "Refusing to overwrite immutable D9-D1 evidence: "
            + str(path)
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


def nfc_casefold(value: str) -> str:
    return unicodedata.normalize(
        "NFC",
        str(value),
    ).casefold()


def candidate_title(
    current_visible_title: str,
    reg_id: str,
) -> str:
    current_visible_title = str(
        current_visible_title
    )
    reg_id = str(reg_id)

    suffix = (
        " — "
        + reg_id
    )

    if not current_visible_title.endswith(
        suffix
    ):
        raise ValueError(
            "Current visible title does not end with exact reg_id suffix: "
            + repr(
                current_visible_title
            )
        )

    if len(
        current_visible_title
    ) <= MAX_TITLE_LENGTH:
        return current_visible_title

    base = current_visible_title[
        : -len(
            suffix
        )
    ]

    room = (
        MAX_TITLE_LENGTH
        - len(
            suffix
        )
        - 1
    )

    if room <= 0:
        raise ValueError(
            "reg_id suffix leaves no room for a human-visible title"
        )

    shortened = (
        base[
            :room
        ].rstrip()
    )

    return (
        shortened
        + "…"
        + suffix
    )


class RecordingControlPlane:
    def __init__(
        self,
        reg_id: str,
        global_rows: list[dict[str, Any]],
    ):
        self.reg_id = str(reg_id)
        self.global_rows = global_rows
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

        page_id = (
            "d9d1-"
            + self.reg_id
            + "-"
            + str(
                self.counter
            )
        )

        row = {
            "reg_id":
                self.reg_id,
            "call_index":
                self.counter,
            "operation_key":
                str(
                    operation_key
                ),
            "current_title":
                str(
                    title
                ),
            "body_nonempty":
                bool(
                    str(
                        body
                    )
                ),
            "parent_id":
                str(
                    parent_id
                ),
            "page_id":
                page_id,
        }

        self.calls.append(
            row
        )
        self.global_rows.append(
            row
        )

        return (
            page_id,
            "created",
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
                        for key, value
                        in kwargs.items()
                    },
            }
        )
        raise AssertionError(
            "publish_regulation bypassed supplied recording control plane"
        )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D9-D1 — LOCAL TITLE-LENGTH ROOT-CAUSE + 255-CAP STRATEGY AUDIT"
    )
    print("=" * 120)

    evidence: dict[str, Any] = {
        "phase":
            "P1-07C4F-D9-D1",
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
                    str(
                        method
                    ).upper(),
                "url":
                    str(
                        url
                    ).split(
                        "?",
                        1,
                    )[0],
            }
        )
        raise AssertionError(
            "HTTP IS FORBIDDEN IN D9-D1"
        )

    requests.sessions.Session.request = (
        block_http
    )

    protected_before = {
        "production":
            PRODUCTION.read_bytes(),
        "production_backup":
            PRODUCTION_BACKUP.read_bytes(),
        "state":
            C4F_STATE.read_bytes(),
        "state_d9_backup":
            C4F_STATE_D9_BACKUP.read_bytes(),
        "stage4_sums":
            STAGE4_SUMS.read_bytes(),
        "d9_evidence":
            D9_EVIDENCE.read_bytes(),
        "d9_journal":
            D9_JOURNAL.read_bytes(),
    }

    try:
        print()
        print(
            "1. FROZEN D7 / D8 / D9 RED CHAIN"
        )
        print("-" * 120)

        frozen = {}
        frozen_green = True

        for (
            relative,
            expected,
        ) in EXPECTED_HASHES.items():
            path = (
                ROOT
                / relative
            )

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
            "frozen_chain_green"
        ] = frozen_green

        if not frozen_green:
            raise RuntimeError(
                "Frozen D7/D8/D9 chain changed"
            )

        d7 = load_json(
            D7_EVIDENCE
        )
        d8 = load_json(
            D8_EVIDENCE
        )
        d9 = load_json(
            D9_EVIDENCE
        )
        journal = load_json(
            D9_JOURNAL
        )

        semantic_checks = {
            "D7_GREEN":
                (
                    d7.get(
                        "status"
                    )
                    == "GREEN"
                    and d7.get(
                        "classification"
                    )
                    == (
                        "DISTINCT_POST_PATCH_SPACE_UNIQUE_TITLE_BEHAVIORAL_GREEN"
                    )
                ),
            "D8_GREEN":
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
            "D9_RED":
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
                ),
            "D9_state_still_original":
                (
                    d9.get(
                        "c4f_state_sha256_final"
                    )
                    == EXPECTED_HASHES[
                        "tests_manual/test_p1_07c4f/real_publication_state.json"
                    ]
                ),
            "D9_production_unchanged":
                (
                    d9.get(
                        "production_sha256_final"
                    )
                    == EXPECTED_HASHES[
                        "modules/confluencer.py"
                    ]
                ),
            "D9_no_state_migration_reached":
                (
                    journal.get(
                        "phase"
                    )
                    == "D9_RED_PRESERVED"
                    and all(
                        (
                            row.get(
                                "phase"
                            )
                            not in {
                                "REAL_CHECKPOINT_MIGRATED",
                                "ARTICLE_RESUME_GREEN",
                                "D9_GREEN_COMPLETE",
                            }
                        )
                        for row
                        in (
                            journal.get(
                                "history"
                            )
                            or []
                        )
                        if isinstance(
                            row,
                            dict,
                        )
                    )
                ),
        }

        for (
            name,
            passed,
        ) in semantic_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        evidence[
            "semantic_chain"
        ] = semantic_checks
        evidence[
            "checks"
        ][
            "semantic_chain_green"
        ] = all(
            semantic_checks.values()
        )

        if not all(
            semantic_checks.values()
        ):
            raise RuntimeError(
                "D7/D8/D9 semantic chain failed"
            )

        print()
        print(
            "2. FULL SEALED STAGE4 CURRENT PRODUCTION PLANNING"
        )
        print("-" * 120)

        confluencer = (
            importlib.import_module(
                "modules.confluencer"
            )
        )

        publish_regulation = (
            confluencer.publish_regulation
        )

        chunked_files = sorted(
            STAGE4_ROOT.glob(
                "*/json/*_chunked.json"
            )
        )

        reg_ids = [
            path.parents[
                1
            ].name
            for path
            in chunked_files
        ]

        discovery_green = (
            len(
                chunked_files
            )
            == EXPECTED_DOCS
            and len(
                set(
                    reg_ids
                )
            )
            == EXPECTED_DOCS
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
                "Stage4 sealed document discovery changed"
            )

        all_rows: list[
            dict[
                str,
                Any,
            ]
        ] = []
        document_results = []
        failed_documents = []
        bypass_calls = []

        for (
            index,
            path,
        ) in enumerate(
            chunked_files,
            start=1,
        ):
            reg_id = (
                path.parents[
                    1
                ].name
            )

            cp = (
                RecordingControlPlane(
                    reg_id,
                    all_rows,
                )
            )

            bypass = (
                BypassSentinel()
            )

            try:
                result = (
                    publish_regulation(
                        reg_id=reg_id,
                        json_chunked_path=path,
                        client=bypass,
                        root_page_id=(
                            "d9d1-root:"
                            + reg_id
                        ),
                        control_plane=cp,
                    )
                )

            except Exception as exc:
                failed_documents.append(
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

            bypass_calls.extend(
                bypass.calls
            )

            document_results.append(
                {
                    "reg_id":
                        reg_id,
                    "call_count":
                        len(
                            cp.calls
                        ),
                    "result":
                        result,
                }
            )

            if (
                index
                % 25
                == 0
                or index
                == len(
                    chunked_files
                )
            ):
                print(
                    "planned "
                    + str(
                        index
                    )
                    + "/"
                    + str(
                        len(
                            chunked_files
                        )
                    )
                    + "; page operations="
                    + str(
                        len(
                            all_rows
                        )
                    )
                )

        planning_checks = {
            "all_256_documents_planned":
                (
                    failed_documents
                    == []
                    and len(
                        document_results
                    )
                    == EXPECTED_DOCS
                ),
            "exact_5910_page_operations":
                len(
                    all_rows
                )
                == EXPECTED_PAGE_OPS,
            "control_plane_bypass_zero":
                bypass_calls
                == [],
            "all_bodies_nonempty":
                all(
                    row[
                        "body_nonempty"
                    ]
                    for row
                    in all_rows
                ),
        }

        for (
            name,
            passed,
        ) in planning_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            planning_checks.values()
        ):
            raise RuntimeError(
                "Full current production planning failed"
            )

        evidence[
            "planning"
        ] = {
            "checks":
                planning_checks,
            "document_results":
                document_results,
            "failed_documents":
                failed_documents,
            "total_page_operations":
                len(
                    all_rows
                ),
        }

        print()
        print(
            "3. CURRENT TITLE-LENGTH CONTRACT — EXPECTED PRODUCT RED"
        )
        print("-" * 120)

        current_lengths = [
            len(
                row[
                    "current_title"
                ]
            )
            for row
            in all_rows
        ]

        over_255 = [
            {
                "reg_id":
                    row[
                        "reg_id"
                    ],
                "call_index":
                    row[
                        "call_index"
                    ],
                "operation_key":
                    row[
                        "operation_key"
                    ],
                "length":
                    len(
                        row[
                            "current_title"
                        ]
                    ),
                "title":
                    row[
                        "current_title"
                    ],
            }
            for row
            in all_rows
            if len(
                row[
                    "current_title"
                ]
            )
            > MAX_TITLE_LENGTH
        ]

        max_current = max(
            current_lengths,
            default=0,
        )

        aifmd_rows = [
            row
            for row
            in all_rows
            if row[
                "reg_id"
            ]
            == AIFMD_REG_ID
        ]

        aifmd_max_rows = [
            row
            for row
            in aifmd_rows
            if len(
                row[
                    "current_title"
                ]
            )
            == max(
                (
                    len(
                        item[
                            "current_title"
                        ]
                    )
                    for item
                    in aifmd_rows
                ),
                default=0,
            )
        ]

        d9_regulation_262_confirmed = (
            any(
                len(
                    row[
                        "current_title"
                    ]
                )
                == 262
                and row[
                    "current_title"
                ].endswith(
                    " — "
                    + AIFMD_REG_ID
                )
                for row
                in aifmd_rows
            )
        )

        current_red_checks = {
            "current_has_over_255":
                len(
                    over_255
                )
                > 0,
            "current_max_exact_262":
                max_current
                == 262,
            "aifmd_real_d9_target_262_present":
                d9_regulation_262_confirmed,
            "current_all_titles_255_or_less":
                all(
                    length
                    <= MAX_TITLE_LENGTH
                    for length
                    in current_lengths
                ),
        }

        print(
            "current max title length:",
            max_current,
        )
        print(
            "current >255 occurrences:",
            len(
                over_255
            ),
        )

        for (
            name,
            passed,
        ) in current_red_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        current_expected_red = (
            current_red_checks[
                "current_has_over_255"
            ]
            and current_red_checks[
                "current_max_exact_262"
            ]
            and current_red_checks[
                "aifmd_real_d9_target_262_present"
            ]
            and not current_red_checks[
                "current_all_titles_255_or_less"
            ]
        )

        if not current_expected_red:
            raise RuntimeError(
                "Current title-length RED does not match the expected 262-character anatomy"
            )

        evidence[
            "current_title_length_audit"
        ] = {
            "max_length":
                max_current,
            "over_255_count":
                len(
                    over_255
                ),
            "over_255_rows":
                over_255,
            "checks":
                current_red_checks,
            "aifmd_longest_rows":
                [
                    {
                        "operation_key":
                            row[
                                "operation_key"
                            ],
                        "length":
                            len(
                                row[
                                    "current_title"
                                ]
                            ),
                        "title":
                            row[
                                "current_title"
                            ],
                    }
                    for row
                    in aifmd_max_rows
                ],
        }

        evidence[
            "checks"
        ][
            "current_262_title_product_red_confirmed"
        ] = True

        print()
        print(
            "4. CANDIDATE 255-CAP + ELLIPSIS STRATEGY"
        )
        print("-" * 120)

        candidate_rows = []

        for row in all_rows:
            candidate = (
                candidate_title(
                    row[
                        "current_title"
                    ],
                    row[
                        "reg_id"
                    ],
                )
            )

            candidate_rows.append(
                {
                    **row,
                    "candidate_title":
                        candidate,
                    "current_length":
                        len(
                            row[
                                "current_title"
                            ]
                        ),
                    "candidate_length":
                        len(
                            candidate
                        ),
                    "truncated":
                        (
                            candidate
                            != row[
                                "current_title"
                            ]
                        ),
                }
            )

        candidate_lengths = [
            row[
                "candidate_length"
            ]
            for row
            in candidate_rows
        ]

        truncated_rows = [
            row
            for row
            in candidate_rows
            if row[
                "truncated"
            ]
        ]

        exact_groups = defaultdict(
            list
        )
        fold_groups = defaultdict(
            list
        )

        intra_exact = defaultdict(
            list
        )
        intra_fold = defaultdict(
            list
        )

        for row in candidate_rows:
            title = row[
                "candidate_title"
            ]
            reg_id = row[
                "reg_id"
            ]

            exact_groups[
                title
            ].append(
                row
            )

            fold_groups[
                nfc_casefold(
                    title
                )
            ].append(
                row
            )

            intra_exact[
                (
                    reg_id,
                    title,
                )
            ].append(
                row
            )

            intra_fold[
                (
                    reg_id,
                    nfc_casefold(
                        title
                    ),
                )
            ].append(
                row
            )

        exact_collisions = {
            key:
                rows
            for (
                key,
                rows,
            ) in exact_groups.items()
            if len(
                rows
            )
            > 1
        }

        fold_collisions = {
            key:
                rows
            for (
                key,
                rows,
            ) in fold_groups.items()
            if len(
                rows
            )
            > 1
        }

        intra_exact_collisions = {
            key:
                rows
            for (
                key,
                rows,
            ) in intra_exact.items()
            if len(
                rows
            )
            > 1
        }

        intra_fold_collisions = {
            key:
                rows
            for (
                key,
                rows,
            ) in intra_fold.items()
            if len(
                rows
            )
            > 1
        }

        candidate_operation_keys = [
            row[
                "operation_key"
            ]
            for row
            in candidate_rows
        ]

        current_operation_keys = [
            row[
                "operation_key"
            ]
            for row
            in all_rows
        ]

        aifmd_candidate_rows = [
            row
            for row
            in candidate_rows
            if row[
                "reg_id"
            ]
            == AIFMD_REG_ID
        ]

        expected_article_targets = {
            (
                AIFMD_ARTICLE_69A
                + " — "
                + AIFMD_REG_ID
            ),
            (
                AIFMD_ARTICLE_69_DASH_A
                + " — "
                + AIFMD_REG_ID
            ),
        }

        aifmd_article_targets_observed = {
            row[
                "candidate_title"
            ]
            for row
            in aifmd_candidate_rows
            if (
                AIFMD_ARTICLE_69A
                in row[
                    "candidate_title"
                ]
                or AIFMD_ARTICLE_69_DASH_A
                in row[
                    "candidate_title"
                ]
            )
        }

        aifmd_truncated = [
            row
            for row
            in aifmd_candidate_rows
            if row[
                "truncated"
            ]
        ]

        candidate_checks = {
            "exact_5910_rows":
                len(
                    candidate_rows
                )
                == EXPECTED_PAGE_OPS,
            "operation_keys_order_byte_semantics_preserved":
                candidate_operation_keys
                == current_operation_keys,
            "all_titles_255_or_less":
                all(
                    length
                    <= MAX_TITLE_LENGTH
                    for length
                    in candidate_lengths
                ),
            "max_title_length_exact_255":
                max(
                    candidate_lengths,
                    default=0,
                )
                == 255,
            "all_titles_crlf_free":
                all(
                    (
                        "\n"
                        not in row[
                            "candidate_title"
                        ]
                        and "\r"
                        not in row[
                            "candidate_title"
                        ]
                    )
                    for row
                    in candidate_rows
                ),
            "all_titles_keep_exact_reg_id_suffix":
                all(
                    row[
                        "candidate_title"
                    ].endswith(
                        " — "
                        + row[
                            "reg_id"
                        ]
                    )
                    for row
                    in candidate_rows
                ),
            "zero_exact_space_wide_collisions":
                exact_collisions
                == {},
            "zero_nfc_casefold_space_wide_collisions":
                fold_collisions
                == {},
            "zero_intra_document_exact_collisions":
                intra_exact_collisions
                == {},
            "zero_intra_document_nfc_casefold_collisions":
                intra_fold_collisions
                == {},
            "truncation_only_applies_to_current_over_255_rows":
                (
                    len(
                        truncated_rows
                    )
                    == len(
                        over_255
                    )
                    and {
                        (
                            row[
                                "reg_id"
                            ],
                            row[
                                "operation_key"
                            ],
                        )
                        for row
                        in truncated_rows
                    }
                    == {
                        (
                            row[
                                "reg_id"
                            ],
                            row[
                                "operation_key"
                            ],
                        )
                        for row
                        in over_255
                    }
                ),
            "aifmd_two_article_titles_unchanged":
                aifmd_article_targets_observed
                == expected_article_targets,
            "aifmd_has_exactly_one_truncated_row":
                len(
                    aifmd_truncated
                )
                == 1,
            "aifmd_truncated_regulation_exact_255":
                (
                    len(
                        aifmd_truncated
                    )
                    == 1
                    and aifmd_truncated[
                        0
                    ][
                        "candidate_length"
                    ]
                    == 255
                    and aifmd_truncated[
                        0
                    ][
                        "candidate_title"
                    ].endswith(
                        "… — "
                        + AIFMD_REG_ID
                    )
                ),
        }

        for (
            name,
            passed,
        ) in candidate_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        candidate_green = all(
            candidate_checks.values()
        )

        print(
            "candidate truncated rows:",
            len(
                truncated_rows
            ),
        )
        print(
            "candidate exact collision groups:",
            len(
                exact_collisions
            ),
        )
        print(
            "candidate NFC+casefold collision groups:",
            len(
                fold_collisions
            ),
        )

        evidence[
            "candidate_255_cap_audit"
        ] = {
            "checks":
                candidate_checks,
            "max_title_length":
                max(
                    candidate_lengths,
                    default=0,
                ),
            "truncated_count":
                len(
                    truncated_rows
                ),
            "truncated_rows":
                [
                    {
                        "reg_id":
                            row[
                                "reg_id"
                            ],
                        "operation_key":
                            row[
                                "operation_key"
                            ],
                        "current_length":
                            row[
                                "current_length"
                            ],
                        "candidate_length":
                            row[
                                "candidate_length"
                            ],
                        "current_title":
                            row[
                                "current_title"
                            ],
                        "candidate_title":
                            row[
                                "candidate_title"
                            ],
                    }
                    for row
                    in truncated_rows
                ],
            "exact_collision_group_count":
                len(
                    exact_collisions
                ),
            "nfc_casefold_collision_group_count":
                len(
                    fold_collisions
                ),
            "intra_document_exact_collision_group_count":
                len(
                    intra_exact_collisions
                ),
            "intra_document_nfc_casefold_collision_group_count":
                len(
                    intra_fold_collisions
                ),
            "aifmd_candidate_rows":
                [
                    {
                        "operation_key":
                            row[
                                "operation_key"
                            ],
                        "current_length":
                            row[
                                "current_length"
                            ],
                        "candidate_length":
                            row[
                                "candidate_length"
                            ],
                        "current_title":
                            row[
                                "current_title"
                            ],
                        "candidate_title":
                            row[
                                "candidate_title"
                            ],
                        "truncated":
                            row[
                                "truncated"
                            ],
                    }
                    for row
                    in aifmd_candidate_rows
                ],
        }

        evidence[
            "checks"
        ][
            "candidate_255_cap_strategy_green"
        ] = candidate_green

        if not candidate_green:
            raise RuntimeError(
                "Candidate 255-cap strategy is not GREEN over full Stage4"
            )

        print()
        print(
            "5. IMMUTABILITY / ZERO NETWORK"
        )
        print("-" * 120)

        final_checks = {
            "production_byte_identical":
                PRODUCTION.read_bytes()
                == protected_before[
                    "production"
                ],
            "production_backup_byte_identical":
                PRODUCTION_BACKUP.read_bytes()
                == protected_before[
                    "production_backup"
                ],
            "real_checkpoint_byte_identical":
                C4F_STATE.read_bytes()
                == protected_before[
                    "state"
                ],
            "d9_state_backup_byte_identical":
                C4F_STATE_D9_BACKUP.read_bytes()
                == protected_before[
                    "state_d9_backup"
                ],
            "stage4_sums_byte_identical":
                STAGE4_SUMS.read_bytes()
                == protected_before[
                    "stage4_sums"
                ],
            "d9_evidence_byte_identical":
                D9_EVIDENCE.read_bytes()
                == protected_before[
                    "d9_evidence"
                ],
            "d9_journal_byte_identical":
                D9_JOURNAL.read_bytes()
                == protected_before[
                    "d9_journal"
                ],
            "zero_http_attempts":
                network_attempts
                == [],
        }

        for (
            name,
            passed,
        ) in final_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        evidence[
            "immutability"
        ] = final_checks
        evidence[
            "checks"
        ][
            "immutability_zero_network_green"
        ] = all(
            final_checks.values()
        )

        all_green = all(
            value is True
            for value
            in evidence[
                "checks"
            ].values()
        )

        if not all_green:
            raise RuntimeError(
                "At least one D9-D1 final check is RED"
            )

        evidence[
            "status"
        ] = "GREEN"
        evidence[
            "classification"
        ] = (
            "CURRENT_262_TITLE_PRODUCT_RED_AND_255_ELLIPSIS_CAP_STRATEGY_GREEN"
        )
        evidence[
            "decision"
        ] = (
            "Do not retry the historical D9 PUT. The current visible-title "
            "contract is invalid for Confluence's 255-character page-title "
            "limit. A guarded product patch may now cap only overlength visible "
            "titles with an ellipsis while preserving the full reg_id suffix and "
            "all operation keys. After a distinct post-patch GREEN, a new real "
            "recovery harness may be designed."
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
            "D9_D1_TITLE_LENGTH_DIAGNOSTIC_OR_CANDIDATE_RED"
        )
        evidence[
            "error"
        ] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D9-D1 RED:",
            evidence[
                "error"
            ],
        )

    finally:
        requests.sessions.Session.request = (
            original_request
        )

        evidence[
            "network_attempts"
        ] = network_attempts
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
            "d9_state_backup_sha256_final"
        ] = (
            digest(
                C4F_STATE_D9_BACKUP
            )
            if C4F_STATE_D9_BACKUP.is_file()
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

        print()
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
