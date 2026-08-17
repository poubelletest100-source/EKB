"""
P1-07C4F-D9-D4-V2 — DISTINCT INDEPENDENT POST-PATCH BEHAVIORAL GREEN
FOR CONFLUENCE <=255 VISIBLE-TITLE CONTRACT

Purpose
-------
Independently certify the REAL patched modules/confluencer.py after D9-D3 V2.

This harness does NOT:
- patch production;
- mutate the real C4F checkpoint;
- mutate the D9 state backup;
- mutate Stage4;
- perform any HTTP request;
- resume real Confluence recovery.

It independently compares:
PREPATCH BACKUP:
    modules/confluencer.py.p1_07c4f_d9_d3_v2_pre_patch.bak
PATCHED PRODUCTION:
    modules/confluencer.py

over the full sealed Stage4 corpus using each module's REAL publish_regulation().

Required behavioral result
--------------------------
Across 256 documents / 5,910 logical page operations:
- same operation count and per-document result/statistics;
- same operation_key / parent_id / body SHA256;
- exactly 80 visible-title changes;
- exactly 5,830 visible titles byte-identical;
- the 80 changed rows are exactly the old >255 rows;
- every new title <=255; max exactly 255;
- every new title CR/LF-free;
- every new title preserves exact full " — <reg_id>" suffix;
- every truncated title contains one explicit ellipsis before the suffix;
- zero exact space-wide title collisions;
- zero NFC+casefold space-wide title collisions;
- actual patched titles exactly match an INDEPENDENT local oracle;
- AIFMD two Article visible titles remain unchanged;
- AIFMD regulation title changes from 262 to exactly 255;
- PublicationControlPlane.create_or_update_page remains the certified method;
- patched helper is behaviorally correct;
- frozen D9-D1 / D9-D2 / D9-D3 V1 / D9-D3 V2 chain remains exact;
- checkpoint / D9 state backup / Stage4 / production / prepatch backup are byte-identical during this audit;
- zero HTTP attempts.

Expected classification:
    DISTINCT_POST_PATCH_CONFLUENCE_255_TITLE_BEHAVIORAL_GREEN_V2
"""

from __future__ import annotations

import ast
from collections import defaultdict
from hashlib import sha256
import importlib.util
from importlib.machinery import SourceFileLoader
import json
from pathlib import Path
import sys
from typing import Any
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PRODUCTION = ROOT / "modules" / "confluencer.py"
PREPATCH_BACKUP = (
    ROOT
    / "modules"
    / "confluencer.py.p1_07c4f_d9_d3_v2_pre_patch.bak"
)
PATCH_CANDIDATE = (
    ROOT
    / "tests_manual"
    / ".p1_07c4f_d9_d3_v2_confluencer_candidate.py"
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

D9_D2_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d2_distinct_clean_product_confluence_255_title_contract_red.py"
)
D9_D2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d2"
    / "distinct_clean_product_confluence_255_title_contract_red.json"
)

D9_D3_V1_HARNESS = (
    ROOT
    / "tests_manual"
    / "apply_p1_07c4f_d9_d3_guarded_confluence_255_visible_title_cap_patch.py"
)
D9_D3_V1_CANDIDATE = (
    ROOT
    / "tests_manual"
    / ".p1_07c4f_d9_d3_confluencer_candidate.py"
)
D9_D3_V1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d3"
    / "guarded_confluence_255_title_cap_patch_evidence.json"
)

D9_D3_V2_HARNESS = (
    ROOT
    / "tests_manual"
    / "apply_p1_07c4f_d9_d3_v2_guarded_confluence_255_visible_title_cap_patch.py"
)
D9_D3_V2_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d3_v2"
    / "guarded_confluence_255_title_cap_patch_v2_evidence.json"
)

D9_D4_V1_HARNESS = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d4_distinct_post_patch_confluence_255_title_behavioral_green.py"
)
D9_D4_V1_EVIDENCE = (
    ROOT
    / "tests_manual"
    / "test_p1_07c4f_d9_d4"
    / "distinct_post_patch_confluence_255_title_behavioral_green.json"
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
    / "test_p1_07c4f_d9_d4_v2"
)
OUTPUT_JSON = (
    OUTPUT_DIR
    / "distinct_post_patch_confluence_255_title_behavioral_green_v2.json"
)

EXPECTED_PRODUCTION_SHA256 = (
    "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821"
)
EXPECTED_PREPATCH_SHA256 = (
    "de2635cff76b8f04c1313b3988f0f18c9921614cfc7f631513b477b312886952"
)
EXPECTED_HELPER_SHA256 = (
    "85eb6b19b009656893bb585c475fa68a38ea66752fa7fde255fa5fd24aff7184"
)
EXPECTED_CP_METHOD_SHA256 = (
    "9c99f58c9c53346d9bebff85a0bc498693ee72cc9e3c9fb69fa0cf44a9cc51e9"
)

EXPECTED_HASHES = {
    PRODUCTION:
        EXPECTED_PRODUCTION_SHA256,
    PREPATCH_BACKUP:
        EXPECTED_PREPATCH_SHA256,
    PATCH_CANDIDATE:
        EXPECTED_PRODUCTION_SHA256,
    C4F_STATE:
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    C4F_STATE_D9_BACKUP:
        "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    STAGE4_SUMS:
        "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
    D9_D1_HARNESS:
        "f5810993ee601c501b552b26c3d89dbb1d7407e543fbcb2baa45135c44ea45ac",
    D9_D1_EVIDENCE:
        "516a7cabe72b7570baeed01b936cd031074e1a0b4dbbc34cd37ccc987a0f7f83",
    D9_D2_HARNESS:
        "5819fcd03e79159d47b213f35308a32635cb7e3dfd9c20e02d1ff28d77acfd4f",
    D9_D2_EVIDENCE:
        "27907d641c1d654b5a27ff5fd1ede54fa7d017d63ebc3e9c62b3afae4f93b597",
    D9_D3_V1_HARNESS:
        "4f1f2f718c37ef0c5e6e0f125caf426b5fb2059a8a8b90106618caad999e02a9",
    D9_D3_V1_CANDIDATE:
        "499971c15a2a980a98675d9263d06f67cf676e47a22e4cd9c1f6bbdc17fbd821",
    D9_D3_V1_EVIDENCE:
        "a246a48973125f3d3b4bd992f8777d9ae5736956da015faebffd6048b8363ee6",
    D9_D3_V2_HARNESS:
        "4435a9be013add0f64d77bbe83d9c61fe7fc0e5ca9279e3bad4e781ac8f3fdde",
    D9_D3_V2_EVIDENCE:
        "bde84f62a9ed035bffa8807e60f1757dbc4820236215d5550f6e756ea5074b53",
    D9_D4_V1_HARNESS:
        "cabb8eda1794cd04e706ac2f40854f8e80dad1ae8abd7aa79d913015758e2995",
    D9_D4_V1_EVIDENCE:
        "b7958f2f5127bf999a6515f60fa8b181032c7bc90c26d8b042e645b00b819da7",
    D9_EVIDENCE:
        "d77b0994aa01cf1dc0365d9c2f468521a467be2b4bfe0e65293430aa2a3d958b",
    D9_JOURNAL:
        "3393e3c1c1e66a992ef425b101c6291b6bcba4c4d252c56c1fd14158dc017437",
}

EXPECTED_DOCS = 256
EXPECTED_OPS = 5910
EXPECTED_CHANGED = 80
EXPECTED_UNCHANGED = 5830
EXPECTED_OLD_MAX = 262
EXPECTED_NEW_MAX = 255
MAX_TITLE = 255

AIFMD_REG_ID = "02011L0061-20260416"
AIFMD_ARTICLE_69A = (
    "Article 69a : Assessment of the passport regime"
    " — "
    + AIFMD_REG_ID
)
AIFMD_ARTICLE_69_DASH_A = (
    "Article 69-a : Other review"
    " — "
    + AIFMD_REG_ID
)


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


def write_json(path: Path, payload: Any) -> None:
    if path.exists():
        raise RuntimeError(
            "Refusing to overwrite immutable D9-D4 evidence: "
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


def import_module_from_path(
    path: Path,
    name: str,
):
    # Explicit SourceFileLoader is required because the certified pre-patch
    # source intentionally has a .bak suffix; spec_from_file_location() cannot
    # infer a Python loader from that suffix.
    loader = SourceFileLoader(
        name,
        str(path),
    )
    spec = importlib.util.spec_from_loader(
        name,
        loader,
    )
    if spec is None:
        raise RuntimeError(
            "Could not create explicit source-loader spec: "
            + str(path)
        )
    module = importlib.util.module_from_spec(
        spec
    )
    loader.exec_module(
        module
    )
    return module


def top_functions(tree):
    return {
        node.name: node
        for node in tree.body
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        )
    }


def top_classes(tree):
    return {
        node.name: node
        for node in tree.body
        if isinstance(
            node,
            ast.ClassDef,
        )
    }


def class_methods(node):
    return {
        child.name: child
        for child in node.body
        if isinstance(
            child,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        )
    }


def node_source(
    source: str,
    node,
) -> str:
    value = ast.get_source_segment(
        source,
        node,
    )
    if value is None:
        raise RuntimeError(
            "AST source segment unavailable"
        )
    return value


def node_hash(
    source: str,
    node,
) -> str:
    return text_digest(
        node_source(
            source,
            node,
        )
    )


def helper_hash(source: str) -> str:
    node = top_functions(
        ast.parse(
            source
        )
    ).get(
        "_confluence_visible_title"
    )
    if node is None:
        raise RuntimeError(
            "_confluence_visible_title missing"
        )
    return node_hash(
        source,
        node,
    )


def cp_method_hash(source: str) -> str:
    cls = top_classes(
        ast.parse(
            source
        )
    ).get(
        "PublicationControlPlane"
    )
    if cls is None:
        raise RuntimeError(
            "PublicationControlPlane missing"
        )
    method = class_methods(
        cls
    ).get(
        "create_or_update_page"
    )
    if method is None:
        raise RuntimeError(
            "PublicationControlPlane.create_or_update_page missing"
        )
    return node_hash(
        source,
        method,
    )


class RecordingCP:
    def __init__(
        self,
        reg_id: str,
        rows: list[dict[str, Any]],
    ):
        self.reg_id = str(
            reg_id
        )
        self.rows = rows
        self.counter = 0
        self.calls = []

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        self.counter += 1

        body_text = str(
            body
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
            "title":
                str(
                    title
                ),
            "parent_id":
                str(
                    parent_id
                ),
            "body_sha256":
                text_digest(
                    body_text
                ),
            "body_nonempty":
                bool(
                    body_text
                ),
        }

        self.calls.append(
            row
        )
        self.rows.append(
            row
        )

        return (
            f"d9d4-{self.reg_id}-{self.counter}",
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
            "publish_regulation bypassed supplied control plane"
        )


def plan(
    module,
    label: str,
) -> dict[str, Any]:
    publish = getattr(
        module,
        "publish_regulation",
        None,
    )
    if not callable(
        publish
    ):
        raise RuntimeError(
            label
            + ": publish_regulation missing"
        )

    files = sorted(
        STAGE4_ROOT.glob(
            "*/json/*_chunked.json"
        )
    )
    reg_ids = [
        path.parents[
            1
        ].name
        for path
        in files
    ]

    if not (
        len(
            files
        )
        == EXPECTED_DOCS
        and len(
            set(
                reg_ids
            )
        )
        == EXPECTED_DOCS
    ):
        raise RuntimeError(
            label
            + ": Stage4 discovery mismatch"
        )

    rows = []
    docs = []
    failures = []
    bypass_calls = []

    for index, path in enumerate(
        files,
        start=1,
    ):
        reg_id = path.parents[
            1
        ].name

        cp = RecordingCP(
            reg_id,
            rows,
        )
        bypass = BypassSentinel()

        try:
            result = publish(
                reg_id=reg_id,
                json_chunked_path=path,
                client=bypass,
                root_page_id=(
                    "D9-D4-SHARED-ROOT:"
                    + reg_id
                ),
                control_plane=cp,
            )
        except Exception as exc:
            failures.append(
                {
                    "reg_id":
                        reg_id,
                    "error":
                        f"{type(exc).__name__}: {exc}",
                }
            )
            continue

        bypass_calls.extend(
            bypass.calls
        )
        docs.append(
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
            % 50
            == 0
            or index
            == len(
                files
            )
        ):
            print(
                f"{label} {index}/{len(files)}; "
                f"page operations={len(rows)}"
            )

    checks = {
        "all_256_documents":
            (
                failures
                == []
                and len(
                    docs
                )
                == EXPECTED_DOCS
            ),
        "exact_5910_operations":
            len(
                rows
            )
            == EXPECTED_OPS,
        "bypass_zero":
            bypass_calls
            == [],
        "all_bodies_nonempty":
            all(
                row[
                    "body_nonempty"
                ]
                for row
                in rows
            ),
    }

    if not all(
        checks.values()
    ):
        raise RuntimeError(
            label
            + " plan failed: "
            + repr(
                checks
            )
        )

    return {
        "rows":
            rows,
        "document_results":
            docs,
        "failures":
            failures,
        "checks":
            checks,
    }


def independent_oracle(
    old_title: str,
    reg_id: str,
) -> str:
    """
    Independent title oracle:
    - assumes old D6 title already has normalized CR/LF and full suffix;
    - preserves it byte-for-byte when <=255;
    - truncates only the human base when >255;
    - preserves full suffix;
    - inserts exactly one U+2026 ellipsis before suffix.
    """
    old_title = str(
        old_title
    )
    reg_id = str(
        reg_id
    )

    suffix = (
        " — "
        + reg_id
    )

    if not old_title.endswith(
        suffix
    ):
        raise RuntimeError(
            "Old title lacks exact reg_id suffix"
        )

    if len(
        old_title
    ) <= MAX_TITLE:
        return old_title

    base = old_title[
        : -len(
            suffix
        )
    ]

    room = (
        MAX_TITLE
        - len(
            suffix
        )
        - 1
    )

    if room <= 0:
        raise RuntimeError(
            "No room for human title"
        )

    return (
        base[
            :room
        ].rstrip()
        + "…"
        + suffix
    )


def nfc_casefold(
    value: str,
) -> str:
    return unicodedata.normalize(
        "NFC",
        str(
            value
        ),
    ).casefold()


def compare(
    old_plan: dict[str, Any],
    new_plan: dict[str, Any],
) -> dict[str, Any]:
    old_rows = old_plan[
        "rows"
    ]
    new_rows = new_plan[
        "rows"
    ]

    if len(
        old_rows
    ) != len(
        new_rows
    ):
        raise RuntimeError(
            "Old/new row count mismatch"
        )

    changed = []
    unchanged = []
    non_title_diffs = []

    for index, (
        old,
        new,
    ) in enumerate(
        zip(
            old_rows,
            new_rows,
        ),
        start=1,
    ):
        non_title_same = (
            old[
                "reg_id"
            ]
            == new[
                "reg_id"
            ]
            and old[
                "call_index"
            ]
            == new[
                "call_index"
            ]
            and old[
                "operation_key"
            ]
            == new[
                "operation_key"
            ]
            and old[
                "parent_id"
            ]
            == new[
                "parent_id"
            ]
            and old[
                "body_sha256"
            ]
            == new[
                "body_sha256"
            ]
            and old[
                "body_nonempty"
            ]
            == new[
                "body_nonempty"
            ]
        )

        if not non_title_same:
            non_title_diffs.append(
                {
                    "index":
                        index,
                    "old":
                        old,
                    "new":
                        new,
                }
            )

        row = {
            "index":
                index,
            "reg_id":
                old[
                    "reg_id"
                ],
            "operation_key":
                old[
                    "operation_key"
                ],
            "old_title":
                old[
                    "title"
                ],
            "new_title":
                new[
                    "title"
                ],
            "old_length":
                len(
                    old[
                        "title"
                    ]
                ),
            "new_length":
                len(
                    new[
                        "title"
                    ]
                ),
        }

        if (
            old[
                "title"
            ]
            == new[
                "title"
            ]
        ):
            unchanged.append(
                row
            )
        else:
            changed.append(
                row
            )

    old_overlength_keys = {
        (
            row[
                "reg_id"
            ],
            row[
                "operation_key"
            ],
        )
        for row
        in old_rows
        if len(
            row[
                "title"
            ]
        )
        > MAX_TITLE
    }

    changed_keys = {
        (
            row[
                "reg_id"
            ],
            row[
                "operation_key"
            ],
        )
        for row
        in changed
    }

    exact_groups = defaultdict(
        list
    )
    fold_groups = defaultdict(
        list
    )

    for row in new_rows:
        exact_groups[
            row[
                "title"
            ]
        ].append(
            row
        )
        fold_groups[
            nfc_casefold(
                row[
                    "title"
                ]
            )
        ].append(
            row
        )

    exact_collisions = {
        key:
            rows
        for key, rows
        in exact_groups.items()
        if len(
            rows
        )
        > 1
    }

    fold_collisions = {
        key:
            rows
        for key, rows
        in fold_groups.items()
        if len(
            rows
        )
        > 1
    }

    oracle_checks = [
        (
            row[
                "new_title"
            ]
            == independent_oracle(
                row[
                    "old_title"
                ],
                row[
                    "reg_id"
                ],
            )
        )
        for row
        in (
            changed
            + unchanged
        )
    ]

    aifmd_old = [
        row
        for row
        in old_rows
        if row[
            "reg_id"
        ]
        == AIFMD_REG_ID
    ]
    aifmd_new = [
        row
        for row
        in new_rows
        if row[
            "reg_id"
        ]
        == AIFMD_REG_ID
    ]

    old_titles = {
        row[
            "title"
        ]
        for row
        in aifmd_old
    }
    new_titles = {
        row[
            "title"
        ]
        for row
        in aifmd_new
    }

    aifmd_old_max = max(
        (
            len(
                row[
                    "title"
                ]
            )
            for row
            in aifmd_old
        ),
        default=0,
    )
    aifmd_new_max = max(
        (
            len(
                row[
                    "title"
                ]
            )
            for row
            in aifmd_new
        ),
        default=0,
    )

    aifmd_changed = [
        row
        for row
        in changed
        if row[
            "reg_id"
        ]
        == AIFMD_REG_ID
    ]

    checks = {
        "old_exact_5910":
            len(
                old_rows
            )
            == EXPECTED_OPS,
        "new_exact_5910":
            len(
                new_rows
            )
            == EXPECTED_OPS,
        "per_document_results_exact":
            old_plan[
                "document_results"
            ]
            == new_plan[
                "document_results"
            ],
        "zero_non_title_diffs":
            non_title_diffs
            == [],
        "changed_exact_80":
            len(
                changed
            )
            == EXPECTED_CHANGED,
        "unchanged_exact_5830":
            len(
                unchanged
            )
            == EXPECTED_UNCHANGED,
        "changed_keys_exact_old_overlength":
            changed_keys
            == old_overlength_keys,
        "old_max_exact_262":
            max(
                len(
                    row[
                        "title"
                    ]
                )
                for row
                in old_rows
            )
            == EXPECTED_OLD_MAX,
        "new_max_exact_255":
            max(
                len(
                    row[
                        "title"
                    ]
                )
                for row
                in new_rows
            )
            == EXPECTED_NEW_MAX,
        "new_all_255_or_less":
            all(
                len(
                    row[
                        "title"
                    ]
                )
                <= MAX_TITLE
                for row
                in new_rows
            ),
        "new_all_crlf_free":
            all(
                "\r"
                not in row[
                    "title"
                ]
                and "\n"
                not in row[
                    "title"
                ]
                for row
                in new_rows
            ),
        "new_all_keep_full_reg_id_suffix":
            all(
                row[
                    "title"
                ].endswith(
                    " — "
                    + row[
                        "reg_id"
                    ]
                )
                for row
                in new_rows
            ),
        "changed_all_have_explicit_ellipsis":
            all(
                (
                    "… — "
                    + row[
                        "reg_id"
                    ]
                )
                in row[
                    "new_title"
                ]
                for row
                in changed
            ),
        "actual_titles_match_independent_oracle":
            all(
                oracle_checks
            ),
        "zero_exact_space_wide_collisions":
            exact_collisions
            == {},
        "zero_nfc_casefold_space_wide_collisions":
            fold_collisions
            == {},
        "aifmd_article_69a_unchanged":
            (
                AIFMD_ARTICLE_69A
                in old_titles
                and AIFMD_ARTICLE_69A
                in new_titles
            ),
        "aifmd_article_69_dash_a_unchanged":
            (
                AIFMD_ARTICLE_69_DASH_A
                in old_titles
                and AIFMD_ARTICLE_69_DASH_A
                in new_titles
            ),
        "aifmd_old_max_exact_262":
            aifmd_old_max
            == 262,
        "aifmd_new_max_exact_255":
            aifmd_new_max
            == 255,
        "aifmd_exactly_one_changed_row":
            len(
                aifmd_changed
            )
            == 1,
        "aifmd_changed_row_old_262_new_255":
            (
                len(
                    aifmd_changed
                )
                == 1
                and aifmd_changed[
                    0
                ][
                    "old_length"
                ]
                == 262
                and aifmd_changed[
                    0
                ][
                    "new_length"
                ]
                == 255
            ),
    }

    return {
        "checks":
            checks,
        "changed_count":
            len(
                changed
            ),
        "unchanged_count":
            len(
                unchanged
            ),
        "old_overlength_count":
            len(
                old_overlength_keys
            ),
        "old_max_title_length":
            max(
                len(
                    row[
                        "title"
                    ]
                )
                for row
                in old_rows
            ),
        "new_max_title_length":
            max(
                len(
                    row[
                        "title"
                    ]
                )
                for row
                in new_rows
            ),
        "exact_collision_group_count":
            len(
                exact_collisions
            ),
        "nfc_casefold_collision_group_count":
            len(
                fold_collisions
            ),
        "non_title_diff_count":
            len(
                non_title_diffs
            ),
        "aifmd_changed_rows":
            aifmd_changed,
        "changed_rows":
            changed,
    }


def semantic_chain() -> dict[str, bool]:
    d1 = load_json(
        D9_D1_EVIDENCE
    )
    d2 = load_json(
        D9_D2_EVIDENCE
    )
    v1 = load_json(
        D9_D3_V1_EVIDENCE
    )
    v2 = load_json(
        D9_D3_V2_EVIDENCE
    )
    d4_v1 = load_json(
        D9_D4_V1_EVIDENCE
    )
    d9 = load_json(
        D9_EVIDENCE
    )

    return {
        "D9_D1_GREEN":
            (
                d1.get(
                    "status"
                )
                == "GREEN"
                and d1.get(
                    "classification"
                )
                == (
                    "CURRENT_262_TITLE_PRODUCT_RED_AND_255_ELLIPSIS_CAP_STRATEGY_GREEN"
                )
            ),
        "D9_D2_CLEAN_PRODUCT_RED":
            (
                d2.get(
                    "status"
                )
                == "RED"
                and d2.get(
                    "classification"
                )
                == (
                    "CLEAN_PRODUCT_CONFLUENCE_255_TITLE_CONTRACT_RED"
                )
            ),
        "D9_D3_V1_HARNESS_RED":
            (
                v1.get(
                    "status"
                )
                == "PATCH_APPLICATOR_RED"
                and v1.get(
                    "classification"
                )
                == "D9_D3_GUARDED_PATCH_APPLICATOR_RED"
                and v1.get(
                    "production_write_reached"
                )
                is False
                and v1.get(
                    "backup_write_reached"
                )
                is False
                and v1.get(
                    "production_sha256_final"
                )
                == EXPECTED_PREPATCH_SHA256
            ),
        "D9_D3_V2_PATCH_GREEN":
            (
                v2.get(
                    "status"
                )
                == "PATCH_APPLIED_GUARDED_GREEN"
                and v2.get(
                    "classification"
                )
                == (
                    "GUARDED_CONFLUENCE_255_VISIBLE_TITLE_CAP_PATCH_V2_GREEN"
                )
                and v2.get(
                    "production_sha256_final"
                )
                == EXPECTED_PRODUCTION_SHA256
                and v2.get(
                    "candidate_sha256_final"
                )
                == EXPECTED_PRODUCTION_SHA256
                and v2.get(
                    "backup_sha256_final"
                )
                == EXPECTED_PREPATCH_SHA256
            ),
        "D9_D4_V1_HARNESS_RED_CONFIRMED":
            (
                d4_v1.get(
                    "status"
                )
                == "RED"
                and d4_v1.get(
                    "classification"
                )
                == "D9_D4_INDEPENDENT_POST_PATCH_CERTIFICATION_RED"
                and "Could not load module:"
                in str(
                    d4_v1.get(
                        "error"
                    )
                    or ""
                )
                and d4_v1.get(
                    "production_sha256_final"
                )
                == EXPECTED_PRODUCTION_SHA256
                and d4_v1.get(
                    "c4f_state_sha256_final"
                )
                == EXPECTED_HASHES[
                    C4F_STATE
                ]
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
                == "GUARDED_REAL_PARTIAL_C4F_RECOVERY_RED"
                and d9.get(
                    "c4f_state_sha256_final"
                )
                == EXPECTED_HASHES[
                    C4F_STATE
                ]
            ),
    }


def helper_examples(
    module,
) -> dict[str, bool]:
    fn = getattr(
        module,
        "_confluence_visible_title",
        None,
    )

    checks = {
        "helper_exists":
            callable(
                fn
            ),
    }

    if not callable(
        fn
    ):
        return checks

    checks[
        "short_title_exact"
    ] = (
        fn(
            "Article 1",
            "REG",
        )
        == "Article 1 — REG"
    )

    checks[
        "newline_normalization_exact"
    ] = (
        fn(
            "A\r\nB\nC\rD",
            "REG",
        )
        == "A B C D — REG"
    )

    long_value = fn(
        "X"
        * 400,
        AIFMD_REG_ID,
    )

    checks[
        "long_exact_255"
    ] = (
        len(
            long_value
        )
        == 255
    )

    checks[
        "long_full_suffix"
    ] = (
        long_value.endswith(
            " — "
            + AIFMD_REG_ID
        )
    )

    checks[
        "long_ellipsis"
    ] = (
        (
            "… — "
            + AIFMD_REG_ID
        )
        in long_value
    )

    try:
        fn(
            "X",
            "",
        )
    except ValueError:
        checks[
            "empty_reg_id_rejected"
        ] = True
    else:
        checks[
            "empty_reg_id_rejected"
        ] = False

    return checks


def main() -> int:
    print("=" * 120)
    print(
        "P1-07C4F-D9-D4-V2 — DISTINCT INDEPENDENT POST-PATCH CONFLUENCE <=255 BEHAVIORAL GREEN"
    )
    print("=" * 120)

    evidence: dict[str, Any] = {
        "phase":
            "P1-07C4F-D9-D4-V2",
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
            "HTTP IS FORBIDDEN IN D9-D4"
        )

    requests.sessions.Session.request = (
        block_http
    )

    protected_before = {
        str(
            path
        ):
            path.read_bytes()
        for path
        in [
            PRODUCTION,
            PREPATCH_BACKUP,
            PATCH_CANDIDATE,
            C4F_STATE,
            C4F_STATE_D9_BACKUP,
            STAGE4_SUMS,
            D9_D1_EVIDENCE,
            D9_D2_EVIDENCE,
            D9_D3_V1_EVIDENCE,
            D9_D3_V2_EVIDENCE,
            D9_D4_V1_EVIDENCE,
            D9_EVIDENCE,
            D9_JOURNAL,
        ]
    }

    try:
        print()
        print(
            "1. FROZEN POST-PATCH CHAIN"
        )
        print("-" * 120)

        frozen = {}
        frozen_green = True

        for path, expected in EXPECTED_HASHES.items():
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
                str(
                    path.relative_to(
                        ROOT
                    )
                )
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
                path.relative_to(
                    ROOT
                ),
                "PASS"
                if passed
                else "FAIL",
            )

        if not frozen_green:
            raise RuntimeError(
                "Frozen post-patch hash chain failed"
            )

        semantics = semantic_chain()

        for name, passed in semantics.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            semantics.values()
        ):
            raise RuntimeError(
                "Frozen semantic chain failed"
            )

        evidence[
            "frozen_hashes"
        ] = frozen
        evidence[
            "semantic_chain"
        ] = semantics
        evidence[
            "checks"
        ][
            "frozen_post_patch_chain_green"
        ] = True

        print()
        print(
            "2. PATCHED STATIC / HELPER CONTRACT"
        )
        print("-" * 120)

        production_source = (
            PRODUCTION.read_text(
                encoding="utf-8"
            )
        )
        backup_source = (
            PREPATCH_BACKUP.read_text(
                encoding="utf-8"
            )
        )

        production_module = (
            import_module_from_path(
                PRODUCTION,
                "p1_07c4f_d9_d4_production",
            )
        )
        backup_module = (
            import_module_from_path(
                PREPATCH_BACKUP,
                "p1_07c4f_d9_d4_prepatch",
            )
        )

        helper_checks = helper_examples(
            production_module
        )

        static_checks = {
            "production_sha_exact":
                digest(
                    PRODUCTION
                )
                == EXPECTED_PRODUCTION_SHA256,
            "prepatch_backup_sha_exact":
                digest(
                    PREPATCH_BACKUP
                )
                == EXPECTED_PREPATCH_SHA256,
            "candidate_equals_production":
                digest(
                    PATCH_CANDIDATE
                )
                == digest(
                    PRODUCTION
                ),
            "patched_helper_hash_exact":
                helper_hash(
                    production_source
                )
                == EXPECTED_HELPER_SHA256,
            "control_plane_method_hash_exact":
                cp_method_hash(
                    production_source
                )
                == EXPECTED_CP_METHOD_SHA256,
            "control_plane_method_same_as_prepatch":
                cp_method_hash(
                    production_source
                )
                == cp_method_hash(
                    backup_source
                ),
        }

        static_checks.update(
            {
                "helper_"
                + key:
                    value
                for key, value
                in helper_checks.items()
            }
        )

        for name, passed in static_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            static_checks.values()
        ):
            raise RuntimeError(
                "Patched static/helper contract failed"
            )

        evidence[
            "static_contract"
        ] = static_checks
        evidence[
            "checks"
        ][
            "patched_static_contract_green"
        ] = True

        print()
        print(
            "3. FULL INDEPENDENT PREPATCH vs PATCHED AUDIT — 256 / 5910"
        )
        print("-" * 120)

        old_plan = plan(
            backup_module,
            "prepatch",
        )
        new_plan = plan(
            production_module,
            "patched",
        )

        comparison = compare(
            old_plan,
            new_plan,
        )

        for name, passed in comparison[
            "checks"
        ].items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        print(
            "changed titles:",
            comparison[
                "changed_count"
            ],
        )
        print(
            "unchanged titles:",
            comparison[
                "unchanged_count"
            ],
        )
        print(
            "old max title length:",
            comparison[
                "old_max_title_length"
            ],
        )
        print(
            "new max title length:",
            comparison[
                "new_max_title_length"
            ],
        )
        print(
            "exact collision groups:",
            comparison[
                "exact_collision_group_count"
            ],
        )
        print(
            "NFC+casefold collision groups:",
            comparison[
                "nfc_casefold_collision_group_count"
            ],
        )

        if not all(
            comparison[
                "checks"
            ].values()
        ):
            raise RuntimeError(
                "Independent full behavioral audit failed"
            )

        evidence[
            "full_behavioral_comparison"
        ] = comparison
        evidence[
            "old_plan_summary"
        ] = {
            "checks":
                old_plan[
                    "checks"
                ],
            "document_results":
                old_plan[
                    "document_results"
                ],
        }
        evidence[
            "new_plan_summary"
        ] = {
            "checks":
                new_plan[
                    "checks"
                ],
            "document_results":
                new_plan[
                    "document_results"
                ],
        }
        evidence[
            "checks"
        ][
            "full_256_5910_behavioral_green"
        ] = True

        print()
        print(
            "4. IMMUTABILITY / ZERO NETWORK SEAL"
        )
        print("-" * 120)

        immutable_checks = {
            "production_byte_identical_during_audit":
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
            "candidate_byte_identical":
                PATCH_CANDIDATE.read_bytes()
                == protected_before[
                    str(
                        PATCH_CANDIDATE
                    )
                ],
            "checkpoint_byte_identical":
                C4F_STATE.read_bytes()
                == protected_before[
                    str(
                        C4F_STATE
                    )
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
            "d9_d1_evidence_byte_identical":
                D9_D1_EVIDENCE.read_bytes()
                == protected_before[
                    str(
                        D9_D1_EVIDENCE
                    )
                ],
            "d9_d2_evidence_byte_identical":
                D9_D2_EVIDENCE.read_bytes()
                == protected_before[
                    str(
                        D9_D2_EVIDENCE
                    )
                ],
            "d9_d3_v1_evidence_byte_identical":
                D9_D3_V1_EVIDENCE.read_bytes()
                == protected_before[
                    str(
                        D9_D3_V1_EVIDENCE
                    )
                ],
            "d9_d3_v2_evidence_byte_identical":
                D9_D3_V2_EVIDENCE.read_bytes()
                == protected_before[
                    str(
                        D9_D3_V2_EVIDENCE
                    )
                ],
            "d9_d4_v1_evidence_byte_identical":
                D9_D4_V1_EVIDENCE.read_bytes()
                == protected_before[
                    str(
                        D9_D4_V1_EVIDENCE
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
            "zero_http_attempts":
                network_attempts
                == [],
        }

        for name, passed in immutable_checks.items():
            print(
                name + ":",
                "PASS"
                if passed
                else "FAIL",
            )

        if not all(
            immutable_checks.values()
        ):
            raise RuntimeError(
                "Immutability/network seal failed"
            )

        evidence[
            "immutability"
        ] = immutable_checks
        evidence[
            "checks"
        ][
            "immutability_zero_network_green"
        ] = True

        if not all(
            value is True
            for value
            in evidence[
                "checks"
            ].values()
        ):
            raise RuntimeError(
                "Final D9-D4 checks incomplete"
            )

        evidence[
            "status"
        ] = "GREEN"
        evidence[
            "classification"
        ] = (
            "DISTINCT_POST_PATCH_CONFLUENCE_255_TITLE_BEHAVIORAL_GREEN_V2"
        )
        evidence[
            "decision"
        ] = (
            "The <=255 visible-title product patch is independently certified "
            "over the full sealed 256-document / 5910-operation Stage4 corpus. "
            "The historical D9 recovery must still not be rerun. A new distinct "
            "real recovery harness may now be designed against the patched "
            "production, preserving the historical D9 evidence/journal and "
            "performing explicit guarded recovery-state migration only after "
            "read-only real preflight."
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
            "D9_D4_V2_INDEPENDENT_POST_PATCH_CERTIFICATION_RED"
        )
        evidence[
            "error"
        ] = (
            f"{type(exc).__name__}: {exc}"
        )

        print()
        print(
            "P1-07C4F-D9-D4 RED:",
            evidence[
                "error"
            ],
        )
        print(
            "Preserve production and all evidence exactly; "
            "do not patch or resume real recovery automatically."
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
            "prepatch_backup_sha256_final"
        ] = (
            digest(
                PREPATCH_BACKUP
            )
            if PREPATCH_BACKUP.is_file()
            else None
        )
        evidence[
            "candidate_sha256_final"
        ] = (
            digest(
                PATCH_CANDIDATE
            )
            if PATCH_CANDIDATE.is_file()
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
            "Production SHA256:",
            evidence[
                "production_sha256_final"
            ],
        )
        print(
            "Prepatch backup SHA256:",
            evidence[
                "prepatch_backup_sha256_final"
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
        print(
            "Network attempts:",
            network_attempts,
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
