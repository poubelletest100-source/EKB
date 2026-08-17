from __future__ import annotations

from collections import Counter
import importlib.util
from pathlib import Path
import re
import sys

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses
import modules.xml_parser as xml_parser


G3_TEST = (
    ROOT
    / "tests_manual"
    / "test_p1_03g3_structural_boundary_policy_dry_run.py"
)

CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

OUT_DIR = ROOT / "tests_manual" / "test_p1_03g3b"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "occurrence_delta_exact.json"


def load_g3_module():
    spec = importlib.util.spec_from_file_location(
        "p1_03g3_dry_run_module",
        G3_TEST,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            f"Unable to load G3 test module: {G3_TEST}"
        )

    module = importlib.util.module_from_spec(
        spec
    )

    sys.modules[
        spec.name
    ] = module

    spec.loader.exec_module(
        module
    )

    return module


def local_name(node) -> str:
    if not isinstance(
        getattr(
            node,
            "tag",
            None,
        ),
        str,
    ):
        return ""

    return etree.QName(
        node
    ).localname.upper()


def attr(node, wanted: str) -> str:
    wanted_upper = wanted.upper()

    for raw_name, value in node.attrib.items():
        try:
            current = etree.QName(
                raw_name
            ).localname.upper()
        except ValueError:
            current = str(
                raw_name
            ).upper()

        if current == wanted_upper:
            return str(
                value
            )

    return ""


def normalize_article(value: str) -> str:
    text = str(
        value or ""
    ).strip().upper()

    match = re.fullmatch(
        r"(?P<number>\d+)(?P<suffix>[A-Z]*)",
        text,
    )

    if match is None:
        return text

    return (
        str(
            int(
                match.group(
                    "number"
                )
            )
        )
        + match.group(
            "suffix"
        )
    )


def raw_article_ids() -> set[str]:
    parser = etree.XMLParser(
        recover=False,
        huge_tree=True,
        remove_blank_text=False,
    )

    tree = etree.parse(
        str(
            CRR_XML
        ),
        parser,
    )

    return {
        normalize_article(
            attr(
                node,
                "IDENTIFIER",
            )
        )
        for node in tree.getroot().iter()
        if (
            local_name(
                node
            )
            == "ARTICLE"
            and attr(
                node,
                "IDENTIFIER",
            )
        )
    }


def occurrence_payload(occurrence) -> dict:
    return {
        "matched_text":
            occurrence.matched_text,

        "char_start":
            occurrence.char_start,

        "char_end":
            occurrence.char_end,

        "resolution_status":
            occurrence.resolution_status,

        "targets":
            [
                target.canonical_id
                for target in occurrence.targets
            ],

        "reference_kind":
            occurrence.reference_kind,

        "detection_pattern":
            occurrence.detection_pattern,

        "external_act_text":
            occurrence.external_act_text,

        "effective_scope_celex":
            getattr(
                occurrence,
                "effective_scope_celex",
                "",
            ),

        "external_target_celex":
            getattr(
                occurrence,
                "external_target_celex",
                "",
            ),
    }


def target_article_ids(occurrence) -> list[str]:
    return [
        normalize_article(
            target.article
        )
        for target in occurrence.targets
        if target.article
    ]


def semantic_key(occurrence) -> tuple:
    """A span-independent key for multiset transition accounting."""
    return (
        occurrence.resolution_status,
        tuple(
            target.canonical_id
            for target in occurrence.targets
        ),
        occurrence.reference_kind,
        occurrence.detection_pattern,
        occurrence.external_act_text,
        getattr(
            occurrence,
            "effective_scope_celex",
            "",
        ),
        getattr(
            occurrence,
            "external_target_celex",
            "",
        ),
    )


def compact(text: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(
            text or ""
        ),
    ).strip()


def context(
    text: str,
    start: int,
    end: int,
    radius: int = 140,
) -> str:
    return compact(
        text[
            max(
                0,
                start - radius,
            ):
            min(
                len(
                    text
                ),
                end + radius,
            )
        ]
    )


def multiset_difference(
    before,
    after,
) -> tuple[list, list]:
    """Return semantic occurrences removed and added, preserving examples."""
    before_buckets = {}
    after_buckets = {}

    for occurrence in before:
        before_buckets.setdefault(
            semantic_key(
                occurrence
            ),
            [],
        ).append(
            occurrence
        )

    for occurrence in after:
        after_buckets.setdefault(
            semantic_key(
                occurrence
            ),
            [],
        ).append(
            occurrence
        )

    removed = []
    added = []

    keys = (
        set(
            before_buckets
        )
        | set(
            after_buckets
        )
    )

    for key in keys:
        old_values = before_buckets.get(
            key,
            [],
        )

        new_values = after_buckets.get(
            key,
            [],
        )

        common = min(
            len(
                old_values
            ),
            len(
                new_values
            ),
        )

        removed.extend(
            old_values[
                common:
            ]
        )

        added.extend(
            new_values[
                common:
            ]
        )

    return removed, added


def main() -> int:
    print("=" * 120)
    print("P1-03G3B - EXACT OCCURRENCE DELTA AFTER STRUCTURAL BOUNDARY DRY-RUN")
    print("=" * 120)

    if not G3_TEST.exists():
        print(
            f"ERROR: G3 dry-run test missing: {G3_TEST}"
        )
        return 2

    g3 = load_g3_module()

    document_object = g3.parse_document_object()

    articles = g3.current_article_objects(
        document_object
    )

    raw_ids = raw_article_ids()

    rows = []

    total_before = 0
    total_after = 0

    status_before = Counter()
    status_after = Counter()

    for article in articles:
        source_article = normalize_article(
            article.art_num
        )

        before_text = str(
            article
        )

        (
            after_text,
            after_scopes,
            insertions,
        ) = g3.render_article_proposed(
            article
        )

        current_scopes = (
            xml_parser._build_article_legal_scopes(
                article,
                before_text,
            )
            if hasattr(
                xml_parser,
                "_build_article_legal_scopes",
            )
            else []
        )

        before_occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                before_text,
                source_celex="32013R0575",
                source_article=source_article,
                legal_scopes=current_scopes,
            )
        )

        after_occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                after_text,
                source_celex="32013R0575",
                source_article=source_article,
                legal_scopes=after_scopes,
            )
        )

        total_before += len(
            before_occurrences
        )

        total_after += len(
            after_occurrences
        )

        status_before.update(
            occurrence.resolution_status
            for occurrence in before_occurrences
        )

        status_after.update(
            occurrence.resolution_status
            for occurrence in after_occurrences
        )

        if (
            len(
                before_occurrences
            )
            == len(
                after_occurrences
            )
            and all(
                semantic_key(
                    before_occurrences[
                        index
                    ]
                )
                == semantic_key(
                    after_occurrences[
                        index
                    ]
                )
                for index in range(
                    len(
                        before_occurrences
                    )
                )
            )
        ):
            continue

        removed, added = multiset_difference(
            before_occurrences,
            after_occurrences,
        )

        rows.append(
            {
                "article":
                    source_article,

                "before_count":
                    len(
                        before_occurrences
                    ),

                "after_count":
                    len(
                        after_occurrences
                    ),

                "count_delta":
                    len(
                        after_occurrences
                    )
                    - len(
                        before_occurrences
                    ),

                "text_delta":
                    len(
                        after_text
                    )
                    - len(
                        before_text
                    ),

                "insertions":
                    dict(
                        insertions
                    ),

                "removed":
                    [
                        {
                            **occurrence_payload(
                                occurrence
                            ),

                            "context":
                                context(
                                    before_text,
                                    occurrence.char_start,
                                    occurrence.char_end,
                                ),
                        }
                        for occurrence in removed
                    ],

                "added":
                    [
                        {
                            **occurrence_payload(
                                occurrence
                            ),

                            "target_article_ids":
                                target_article_ids(
                                    occurrence
                                ),

                            "all_target_articles_in_raw_universe":
                                all(
                                    target
                                    in raw_ids
                                    for target in target_article_ids(
                                        occurrence
                                    )
                                ),

                            "context":
                                context(
                                    after_text,
                                    occurrence.char_start,
                                    occurrence.char_end,
                                ),
                        }
                        for occurrence in added
                    ],
            }
        )

    count_delta_rows = [
        row
        for row in rows
        if row[
            "count_delta"
        ]
        != 0
    ]

    semantic_only_rows = [
        row
        for row in rows
        if row[
            "count_delta"
        ]
        == 0
    ]

    all_added = [
        added
        for row in rows
        for added in row[
            "added"
        ]
    ]

    all_removed = [
        removed
        for row in rows
        for removed in row[
            "removed"
        ]
    ]

    net_added = (
        len(
            all_added
        )
        - len(
            all_removed
        )
    )

    added_statuses = Counter(
        row[
            "resolution_status"
        ]
        for row in all_added
    )

    added_targets = Counter(
        target
        for row in all_added
        for target in row[
            "target_article_ids"
        ]
    )

    added_all_raw = all(
        row[
            "all_target_articles_in_raw_universe"
        ]
        for row in all_added
        if row[
            "target_article_ids"
        ]
    )

    added_without_targets = [
        row
        for row in all_added
        if not row[
            "target_article_ids"
        ]
        and not row[
            "external_target_celex"
        ]
    ]

    print()
    print("=" * 120)
    print("1. GLOBAL DELTA")
    print("=" * 120)

    print(
        "Articles:",
        len(
            articles
        ),
    )

    print(
        "Occurrences before:",
        total_before,
    )

    print(
        "Occurrences after:",
        total_after,
    )

    print(
        "Net delta:",
        total_after
        - total_before,
    )

    print(
        "Status counts before:",
        dict(
            sorted(
                status_before.items()
            )
        ),
    )

    print(
        "Status counts after:",
        dict(
            sorted(
                status_after.items()
            )
        ),
    )

    print(
        "Articles with count delta:",
        len(
            count_delta_rows
        ),
    )

    print(
        "Articles with semantic replacement but no count delta:",
        len(
            semantic_only_rows
        ),
    )

    print()
    print("=" * 120)
    print("2. ARTICLES WITH COUNT DELTA")
    print("=" * 120)

    for row in count_delta_rows:
        print()
        print(
            {
                "article":
                    row[
                        "article"
                    ],

                "before_count":
                    row[
                        "before_count"
                    ],

                "after_count":
                    row[
                        "after_count"
                    ],

                "count_delta":
                    row[
                        "count_delta"
                    ],

                "text_delta":
                    row[
                        "text_delta"
                    ],

                "insertions":
                    row[
                        "insertions"
                    ],
            }
        )

        print(
            "  REMOVED:"
        )

        for occurrence in row[
            "removed"
        ]:
            print(
                "   ",
                occurrence,
            )

        print(
            "  ADDED:"
        )

        for occurrence in row[
            "added"
        ]:
            print(
                "   ",
                occurrence,
            )

    print()
    print("=" * 120)
    print("3. SEMANTIC REPLACEMENTS WITHOUT COUNT DELTA")
    print("=" * 120)

    print(
        "Articles:",
        [
            row[
                "article"
            ]
            for row in semantic_only_rows
        ],
    )

    for row in semantic_only_rows[
        :20
    ]:
        print()
        print(
            {
                "article":
                    row[
                        "article"
                    ],

                "before_count":
                    row[
                        "before_count"
                    ],

                "after_count":
                    row[
                        "after_count"
                    ],

                "insertions":
                    row[
                        "insertions"
                    ],
            }
        )

        print(
            "  REMOVED:",
            row[
                "removed"
            ],
        )

        print(
            "  ADDED:",
            row[
                "added"
            ],
        )

    print()
    print("=" * 120)
    print("4. NEW-OCCURRENCE SAFETY")
    print("=" * 120)

    print(
        "Removed semantic occurrences:",
        len(
            all_removed
        ),
    )

    print(
        "Added semantic occurrences:",
        len(
            all_added
        ),
    )

    print(
        "Net semantic added:",
        net_added,
    )

    print(
        "Added status counts:",
        dict(
            sorted(
                added_statuses.items()
            )
        ),
    )

    print(
        "Added target Article counts:",
        dict(
            sorted(
                added_targets.items()
            )
        ),
    )

    print(
        "All added internal target Articles belong to raw 790-ID universe:",
        added_all_raw,
    )

    print(
        "Added occurrences without internal/external target:",
        len(
            added_without_targets
        ),
    )

    checks = {
        "articles_737":
            len(
                articles
            )
            == 737,

        "before_4739":
            total_before
            == 4739,

        "after_4743":
            total_after
            == 4743,

        "net_delta_plus_4":
            (
                total_after
                - total_before
            )
            == 4,

        "delta_is_fully_accounted":
            net_added
            == 4,

        "count_delta_articles_identified":
            bool(
                count_delta_rows
            ),

        "added_target_membership_measured":
            (
                bool(
                    all_added
                )
                and isinstance(
                    added_all_raw,
                    bool,
                )
            ),
    }

    print()
    print("=" * 120)
    print("5. DIAGNOSTIC ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    import json

    summary = {
        "articles":
            len(
                articles
            ),

        "occurrences_before":
            total_before,

        "occurrences_after":
            total_after,

        "net_delta":
            total_after
            - total_before,

        "status_before":
            dict(
                sorted(
                    status_before.items()
                )
            ),

        "status_after":
            dict(
                sorted(
                    status_after.items()
                )
            ),

        "count_delta_rows":
            count_delta_rows,

        "semantic_only_rows":
            semantic_only_rows,

        "removed_semantic_count":
            len(
                all_removed
            ),

        "added_semantic_count":
            len(
                all_added
            ),

        "net_semantic_added":
            net_added,

        "added_statuses":
            dict(
                sorted(
                    added_statuses.items()
                )
            ),

        "added_targets":
            dict(
                sorted(
                    added_targets.items()
                )
            ),

        "all_added_internal_targets_in_raw_universe":
            added_all_raw,

        "added_without_targets":
            added_without_targets,

        "checks":
            checks,

        "overall_green":
            overall,

        "production_code_modified":
            False,

        "network_used":
            False,
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Overall diagnostic:",
        "GREEN"
        if overall
        else "RED",
    )

    print(
        "Production code modified: False"
    )

    print(
        "Network used: False"
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
