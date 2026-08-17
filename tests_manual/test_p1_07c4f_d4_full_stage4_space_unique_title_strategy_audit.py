"""
P1-07C4F-D4 — FULL-STAGE4 SPACE-UNIQUE TITLE STRATEGY AUDIT

Purpose
-------
Before changing production after the confirmed real Confluence space-wide title
collision, audit a prospective naming contract against the ENTIRE sealed Stage4
corpus.

No Confluence write is performed. In fact, ALL HTTP is blocked.

The current real behavior established by D3 is modeled as:
    remote_equivalent_title = submitted_title with CR/LF newlines replaced by spaces

The prospective contract audited here is:
    candidate_title = remote_equivalent_title + " — " + reg_id

where reg_id is the sealed Stage4 document directory identity, e.g.
    02011L0061-20260416

The audit invokes the real production publish_regulation() against a tuple-
compatible in-memory fake client for every sealed Stage4 chunked document, so
the title population is derived from production publication behavior rather
than reconstructed independently.

It reports:
- number of Stage4 documents;
- total planned Confluence page operations;
- current remote-equivalent exact collision groups / occurrences;
- current Unicode-NFC+casefold collision groups / occurrences;
- candidate exact collision groups / occurrences;
- candidate Unicode-NFC+casefold collision groups / occurrences;
- collisions remaining inside a single reg_id;
- maximum title lengths before/after suffix;
- exact AIFMD 069A candidate titles.

Decision rule
-------------
The candidate strategy is GREEN only if:
- all sealed Stage4 documents are planned successfully;
- candidate exact collisions = 0;
- candidate NFC+casefold collisions = 0;
- no intra-document candidate collisions;
- the C4F partial checkpoint remains byte-identical;
- production and sealed Stage4 hashes remain unchanged;
- zero HTTP attempts occur.

This is an audit only. It does NOT patch production and does NOT resume C4F.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import sys
from typing import Any
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"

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

C4F_STATE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f"
    / "real_publication_state.json"
)

D2_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d2"
    / "runs"
    / "20260817T011554.421654Z_space_wide_title_collision_anatomy_v2.json"
)

D3_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d3_real_confluence_regulation_title_normalization_anatomy.py"
)

D3_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d3"
    / "runs"
    / "20260817T012013.028018Z_regulation_title_normalization_anatomy.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d4"
)
RUNS_DIR = OUTPUT_DIR / "runs"

EXPECTED_HASHES = {
    "modules/confluencer.py":
        "b055aaf523c34947aa4346800e70e215a4211ec15898babb4c60170496ed1ac7",
    "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt":
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    "tests_manual/test_p1_07c4f/real_publication_state.json":
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    "tests_manual/test_p1_07c4f_d2/runs/20260817T011554.421654Z_space_wide_title_collision_anatomy_v2.json":
        "330fc8be5e26969aa0510df1be4e508c433a102c10265ff3dc58559a41b157cd",
    "tests_manual/test_p1_07c4f_d3_real_confluence_regulation_title_normalization_anatomy.py":
        "adc2ea4887e2c67167f933cab8cc6eebf3acaa6c6ad3ae46ef6fe70d9f0923fc",
    "tests_manual/test_p1_07c4f_d3/runs/20260817T012013.028018Z_regulation_title_normalization_anatomy.json":
        "c76c8c25279b35eb3a444ce315068c6ac9ae5e7f99d1d42996922b07ca87e2a7",
}

EXPECTED_STAGE4_DOCS = 256

EXPECTED_D3_CLASSIFICATION = (
    "CONFLUENCE_REGULATION_TITLE_NEWLINE_TO_SPACE_NORMALIZATION_CONFIRMED"
)

EXPECTED_D2_CLASSIFICATION = (
    "CONFLUENCE_SPACE_WIDE_ARTICLE_TITLE_COLLISION_CONFIRMED"
)

AIFMD_REG_ID = "02011L0061-20260416"

EXPECTED_AIFMD_BASE_TITLES = {
    "Article 69a : Assessment of the passport regime",
    "Article 69-a : Other review",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def confluence_remote_title(value: str) -> str:
    """
    Proven by C4F-D3 for submitted titles:
    CRLF/CR/LF are represented remotely as ordinary spaces.
    Do not silently collapse any other whitespace here.
    """
    return (
        str(value)
        .replace("\r\n", " ")
        .replace("\r", " ")
        .replace("\n", " ")
    )


def candidate_title(
    submitted_title: str,
    reg_id: str,
) -> str:
    return (
        confluence_remote_title(
            submitted_title
        )
        + " — "
        + str(reg_id)
    )


def collision_key_casefold(
    value: str,
) -> str:
    return unicodedata.normalize(
        "NFC",
        str(value),
    ).casefold()


class AuditTupleClient:
    def __init__(
        self,
        reg_id: str,
        global_rows: list[dict[str, Any]],
    ):
        self.reg_id = reg_id
        self.global_rows = global_rows
        self.calls: list[dict[str, Any]] = []
        self.counter = 0

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        self.counter += 1

        page_id = (
            "audit:"
            + self.reg_id
            + ":"
            + str(self.counter)
        )

        submitted = str(title)
        remote_equivalent = (
            confluence_remote_title(
                submitted
            )
        )
        candidate = candidate_title(
            submitted,
            self.reg_id,
        )

        row = {
            "reg_id":
                self.reg_id,
            "call_index":
                self.counter,
            "parent_id":
                str(parent_id),
            "synthetic_page_id":
                page_id,
            "submitted_title":
                submitted,
            "remote_equivalent_title":
                remote_equivalent,
            "candidate_title":
                candidate,
            "submitted_length":
                len(submitted),
            "remote_equivalent_length":
                len(remote_equivalent),
            "candidate_length":
                len(candidate),
        }

        self.calls.append(row)
        self.global_rows.append(row)

        return (
            page_id,
            "created",
        )


def grouped_collisions(
    rows: list[dict[str, Any]],
    field: str,
    *,
    casefold: bool = False,
) -> list[dict[str, Any]]:
    groups: dict[
        str,
        list[dict[str, Any]],
    ] = defaultdict(list)

    for row in rows:
        value = str(row[field])
        key = (
            collision_key_casefold(value)
            if casefold
            else value
        )
        groups[key].append(row)

    result = []

    for key, members in groups.items():
        if len(members) <= 1:
            continue

        result.append(
            {
                "key":
                    key,
                "count":
                    len(members),
                "titles":
                    sorted(
                        {
                            str(
                                member[field]
                            )
                            for member
                            in members
                        }
                    ),
                "reg_ids":
                    sorted(
                        {
                            str(
                                member["reg_id"]
                            )
                            for member
                            in members
                        }
                    ),
                "members": [
                    {
                        "reg_id":
                            member[
                                "reg_id"
                            ],
                        "call_index":
                            member[
                                "call_index"
                            ],
                        "parent_id":
                            member[
                                "parent_id"
                            ],
                        "synthetic_page_id":
                            member[
                                "synthetic_page_id"
                            ],
                        "submitted_title":
                            member[
                                "submitted_title"
                            ],
                        "remote_equivalent_title":
                            member[
                                "remote_equivalent_title"
                            ],
                        "candidate_title":
                            member[
                                "candidate_title"
                            ],
                    }
                    for member
                    in members
                ],
            }
        )

    result.sort(
        key=lambda item: (
            -item["count"],
            item["key"],
        )
    )
    return result


def collision_occurrences(
    groups: list[dict[str, Any]],
) -> int:
    return sum(
        int(group["count"])
        for group in groups
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D4 — FULL-STAGE4 SPACE-UNIQUE TITLE STRATEGY AUDIT"
    )
    print("=" * 120)

    run_id = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S.%fZ")

    evidence: dict[str, Any] = {
        "phase":
            "P1-07C4F-D4",
        "run_id":
            run_id,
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
            "HTTP IS FORBIDDEN IN C4F-D4"
        )

    requests.sessions.Session.request = (
        block_all_http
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
            frozen_green = (
                frozen_green
                and passed
            )

            frozen[relative] = {
                "expected":
                    expected,
                "actual":
                    actual,
                "pass":
                    passed,
            }

            print(
                relative,
                "PASS"
                if passed
                else "FAIL",
            )

        evidence["frozen"] = frozen
        evidence["checks"][
            "frozen_real_red_diagnostic_chain"
        ] = frozen_green

        if not frozen_green:
            raise RuntimeError(
                "Frozen chain changed"
            )

        d2 = load_json(
            D2_V2_EVIDENCE
        )
        d3 = load_json(
            D3_EVIDENCE
        )

        d2_green = (
            d2.get("status")
            == "DIAGNOSTIC_COMPLETE"
            and d2.get(
                "classification"
            )
            == EXPECTED_D2_CLASSIFICATION
            and d2.get(
                "state_sha256_final"
            )
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c4f/real_publication_state.json"
            ]
        )

        d3_green = (
            d3.get("status")
            == "DIAGNOSTIC_COMPLETE"
            and d3.get(
                "classification"
            )
            == EXPECTED_D3_CLASSIFICATION
            and d3.get(
                "network_write_attempts"
            )
            == []
            and d3.get(
                "real_confluence_write_invoked"
            )
            is False
            and d3.get(
                "production_modified"
            )
            is False
            and d3.get(
                "state_sha256_final"
            )
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c4f/real_publication_state.json"
            ]
        )

        evidence["checks"][
            "d2_space_wide_collision_confirmed"
        ] = d2_green
        evidence["checks"][
            "d3_newline_to_space_normalization_confirmed"
        ] = d3_green

        print(
            "D2 collision proof:",
            "PASS"
            if d2_green
            else "FAIL",
        )
        print(
            "D3 title normalization proof:",
            "PASS"
            if d3_green
            else "FAIL",
        )

        if not (
            d2_green
            and d3_green
        ):
            raise RuntimeError(
                "D2/D3 evidence gate failed"
            )

        state_before = (
            C4F_STATE.read_bytes()
        )

        print()
        print(
            "2. SEALED STAGE4 DOCUMENT DISCOVERY"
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
            len(chunked_files)
            == EXPECTED_STAGE4_DOCS
            and len(set(reg_ids))
            == EXPECTED_STAGE4_DOCS
        )

        evidence["stage4_discovery"] = {
            "document_count":
                len(chunked_files),
            "unique_reg_id_count":
                len(set(reg_ids)),
        }
        evidence["checks"][
            "sealed_stage4_256_unique_documents"
        ] = discovery_green

        print(
            "chunked documents:",
            len(chunked_files),
        )
        print(
            "unique reg_ids:",
            len(set(reg_ids)),
        )
        print(
            "discovery:",
            "PASS"
            if discovery_green
            else "FAIL",
        )

        if not discovery_green:
            raise RuntimeError(
                "Stage4 discovery differs from sealed 256-document scope"
            )

        print()
        print(
            "3. REAL publish_regulation LOCAL PLANNING — ALL 256 DOCUMENTS"
        )
        print("-" * 120)

        module = importlib.import_module(
            "modules.confluencer"
        )
        publish_regulation = getattr(
            module,
            "publish_regulation",
        )

        all_rows: list[
            dict[str, Any]
        ] = []
        document_results = []
        failed_documents = []

        for index, path in enumerate(
            chunked_files,
            start=1,
        ):
            reg_id = (
                path.parents[1].name
            )

            client = AuditTupleClient(
                reg_id,
                all_rows,
            )

            try:
                result = publish_regulation(
                    reg_id=reg_id,
                    json_chunked_path=path,
                    client=client,
                    root_page_id=(
                        "audit-root:"
                        + reg_id
                    ),
                )
            except Exception as exc:
                failed_documents.append(
                    {
                        "reg_id":
                            reg_id,
                        "path":
                            path.relative_to(
                                ROOT
                            ).as_posix(),
                        "error":
                            (
                                f"{type(exc).__name__}: {exc}"
                            ),
                    }
                )
                continue

            document_results.append(
                {
                    "reg_id":
                        reg_id,
                    "path":
                        path.relative_to(
                            ROOT
                        ).as_posix(),
                    "result":
                        result,
                    "call_count":
                        len(
                            client.calls
                        ),
                }
            )

            if (
                index % 25 == 0
                or index
                == len(chunked_files)
            ):
                print(
                    f"planned {index}/{len(chunked_files)} documents; "
                    f"page operations={len(all_rows)}"
                )

        planning_green = (
            failed_documents == []
            and len(document_results)
            == EXPECTED_STAGE4_DOCS
        )

        evidence["planning"] = {
            "document_results":
                document_results,
            "failed_documents":
                failed_documents,
            "total_page_operations":
                len(all_rows),
        }
        evidence["checks"][
            "all_256_documents_planned_without_error"
        ] = planning_green

        print(
            "planned documents:",
            len(document_results),
        )
        print(
            "failed documents:",
            len(failed_documents),
        )
        print(
            "total planned page operations:",
            len(all_rows),
        )

        if not planning_green:
            raise RuntimeError(
                "At least one Stage4 document could not be planned"
            )

        print()
        print(
            "4. CURRENT SPACE-WIDE TITLE COLLISIONS"
        )
        print("-" * 120)

        current_exact = (
            grouped_collisions(
                all_rows,
                "remote_equivalent_title",
                casefold=False,
            )
        )
        current_casefold = (
            grouped_collisions(
                all_rows,
                "remote_equivalent_title",
                casefold=True,
            )
        )

        print(
            "current exact collision groups:",
            len(current_exact),
        )
        print(
            "current exact collision occurrences:",
            collision_occurrences(
                current_exact
            ),
        )
        print(
            "current NFC+casefold collision groups:",
            len(current_casefold),
        )
        print(
            "current NFC+casefold collision occurrences:",
            collision_occurrences(
                current_casefold
            ),
        )

        evidence["current_title_collisions"] = {
            "exact_group_count":
                len(current_exact),
            "exact_occurrence_count":
                collision_occurrences(
                    current_exact
                ),
            "casefold_group_count":
                len(current_casefold),
            "casefold_occurrence_count":
                collision_occurrences(
                    current_casefold
                ),
            "top_exact_groups":
                current_exact[:100],
            "top_casefold_groups":
                current_casefold[:100],
        }

        current_red_confirmed = (
            len(current_exact) > 0
        )
        evidence["checks"][
            "current_space_wide_title_strategy_red_confirmed"
        ] = current_red_confirmed

        print(
            "current strategy RED:",
            "CONFIRMED"
            if current_red_confirmed
            else "NOT CONFIRMED",
        )

        print()
        print(
            "5. CANDIDATE: normalized title + ' — ' + reg_id"
        )
        print("-" * 120)

        candidate_exact = (
            grouped_collisions(
                all_rows,
                "candidate_title",
                casefold=False,
            )
        )
        candidate_casefold = (
            grouped_collisions(
                all_rows,
                "candidate_title",
                casefold=True,
            )
        )

        intra_document_exact = [
            group
            for group in candidate_exact
            if len(
                group["reg_ids"]
            )
            == 1
        ]

        intra_document_casefold = [
            group
            for group in candidate_casefold
            if len(
                group["reg_ids"]
            )
            == 1
        ]

        max_submitted = max(
            (
                row[
                    "submitted_length"
                ]
                for row in all_rows
            ),
            default=0,
        )
        max_remote = max(
            (
                row[
                    "remote_equivalent_length"
                ]
                for row in all_rows
            ),
            default=0,
        )
        max_candidate = max(
            (
                row[
                    "candidate_length"
                ]
                for row in all_rows
            ),
            default=0,
        )

        longest_candidates = sorted(
            all_rows,
            key=lambda row:
                row[
                    "candidate_length"
                ],
            reverse=True,
        )[:20]

        print(
            "candidate exact collision groups:",
            len(candidate_exact),
        )
        print(
            "candidate exact collision occurrences:",
            collision_occurrences(
                candidate_exact
            ),
        )
        print(
            "candidate NFC+casefold collision groups:",
            len(candidate_casefold),
        )
        print(
            "candidate NFC+casefold collision occurrences:",
            collision_occurrences(
                candidate_casefold
            ),
        )
        print(
            "intra-document exact collision groups:",
            len(intra_document_exact),
        )
        print(
            "intra-document NFC+casefold collision groups:",
            len(intra_document_casefold),
        )
        print(
            "max lengths submitted/remote/candidate:",
            max_submitted,
            max_remote,
            max_candidate,
        )

        evidence["candidate_audit"] = {
            "formula":
                (
                    "confluence_remote_title(submitted_title)"
                    " + ' — ' + reg_id"
                ),
            "exact_group_count":
                len(candidate_exact),
            "exact_occurrence_count":
                collision_occurrences(
                    candidate_exact
                ),
            "casefold_group_count":
                len(candidate_casefold),
            "casefold_occurrence_count":
                collision_occurrences(
                    candidate_casefold
                ),
            "intra_document_exact_group_count":
                len(
                    intra_document_exact
                ),
            "intra_document_casefold_group_count":
                len(
                    intra_document_casefold
                ),
            "exact_groups":
                candidate_exact,
            "casefold_groups":
                candidate_casefold,
            "intra_document_exact_groups":
                intra_document_exact,
            "intra_document_casefold_groups":
                intra_document_casefold,
            "max_submitted_length":
                max_submitted,
            "max_remote_equivalent_length":
                max_remote,
            "max_candidate_length":
                max_candidate,
            "longest_candidates":
                [
                    {
                        "reg_id":
                            row[
                                "reg_id"
                            ],
                        "call_index":
                            row[
                                "call_index"
                            ],
                        "candidate_length":
                            row[
                                "candidate_length"
                            ],
                        "candidate_title":
                            row[
                                "candidate_title"
                            ],
                    }
                    for row
                    in longest_candidates
                ],
        }

        candidate_unique = (
            candidate_exact == []
            and candidate_casefold
            == []
            and intra_document_exact
            == []
            and intra_document_casefold
            == []
        )

        evidence["checks"][
            "candidate_space_wide_unique_exact_and_casefold"
        ] = candidate_unique

        print(
            "candidate strategy:",
            "GREEN"
            if candidate_unique
            else "RED",
        )

        print()
        print(
            "6. AIFMD 069A TARGET ORACLE"
        )
        print("-" * 120)

        aifmd_article_rows = [
            row
            for row in all_rows
            if (
                row["reg_id"]
                == AIFMD_REG_ID
                and row[
                    "remote_equivalent_title"
                ]
                in EXPECTED_AIFMD_BASE_TITLES
            )
        ]

        expected_aifmd_candidates = {
            (
                base
                + " — "
                + AIFMD_REG_ID
            )
            for base
            in EXPECTED_AIFMD_BASE_TITLES
        }

        actual_aifmd_candidates = {
            row[
                "candidate_title"
            ]
            for row
            in aifmd_article_rows
        }

        aifmd_green = (
            len(
                aifmd_article_rows
            )
            == 2
            and actual_aifmd_candidates
            == expected_aifmd_candidates
        )

        evidence["aifmd_oracle"] = {
            "rows":
                aifmd_article_rows,
            "expected_candidate_titles":
                sorted(
                    expected_aifmd_candidates
                ),
            "actual_candidate_titles":
                sorted(
                    actual_aifmd_candidates
                ),
        }

        evidence["checks"][
            "aifmd_069a_two_distinct_candidate_titles"
        ] = aifmd_green

        for title in sorted(
            actual_aifmd_candidates
        ):
            print(title)

        print(
            "AIFMD oracle:",
            "PASS"
            if aifmd_green
            else "FAIL",
        )

        print()
        print(
            "7. IMMUTABILITY / NETWORK SEAL"
        )
        print("-" * 120)

        state_unchanged = (
            C4F_STATE.read_bytes()
            == state_before
        )
        production_unchanged = (
            digest(PRODUCTION)
            == EXPECTED_HASHES[
                "modules/confluencer.py"
            ]
        )
        stage4_sums_unchanged = (
            digest(STAGE4_SUMS)
            == EXPECTED_HASHES[
                "tests_manual/test_p1_07c1c/STAGE4_CHUNKED_SHA256SUMS.txt"
            ]
        )
        network_zero = (
            network_attempts == []
        )

        evidence["checks"][
            "c4f_checkpoint_byte_identical"
        ] = state_unchanged
        evidence["checks"][
            "production_unchanged"
        ] = production_unchanged
        evidence["checks"][
            "stage4_seal_unchanged"
        ] = stage4_sums_unchanged
        evidence["checks"][
            "zero_http_attempts"
        ] = network_zero

        for name, value in [
            (
                "checkpoint unchanged",
                state_unchanged,
            ),
            (
                "production unchanged",
                production_unchanged,
            ),
            (
                "Stage4 seal unchanged",
                stage4_sums_unchanged,
            ),
            (
                "zero HTTP attempts",
                network_zero,
            ),
        ]:
            print(
                name + ":",
                "PASS"
                if value
                else "FAIL",
            )

        all_required = [
            frozen_green,
            d2_green,
            d3_green,
            discovery_green,
            planning_green,
            current_red_confirmed,
            candidate_unique,
            aifmd_green,
            state_unchanged,
            production_unchanged,
            stage4_sums_unchanged,
            network_zero,
        ]

        if all(all_required):
            evidence["status"] = "GREEN"
            evidence["classification"] = (
                "FULL_STAGE4_SPACE_UNIQUE_REG_ID_SUFFIX_STRATEGY_GREEN"
            )
            evidence["decision"] = (
                "The full sealed 256-document Stage4 publication surface "
                "proves that newline-normalized human title + ' — ' + reg_id "
                "is space-wide unique under both exact and NFC+casefold "
                "comparison. This candidate may now be frozen as the target "
                "behavior for a distinct local RED before a guarded production patch."
            )
        else:
            evidence["status"] = "RED"
            evidence["classification"] = (
                "FULL_STAGE4_REG_ID_SUFFIX_STRATEGY_INSUFFICIENT"
            )
            evidence["decision"] = (
                "Do not patch production with the reg_id suffix strategy. "
                "Inspect remaining candidate collision groups and design a "
                "stronger stable discriminator."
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
            "C4F_D4_HARNESS_OR_PRECONDITION_RED"
        )
        evidence["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D4 HARNESS RED:",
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

        RUNS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        evidence_path = (
            RUNS_DIR
            / (
                run_id
                + "_full_stage4_space_unique_title_strategy_audit.json"
            )
        )

        if evidence_path.exists():
            raise RuntimeError(
                "Refusing to overwrite D4 evidence"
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
        if evidence["status"]
        == "GREEN"
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
