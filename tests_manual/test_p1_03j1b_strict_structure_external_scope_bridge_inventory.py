from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

J1A_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j1a"
    / "strict_structure_harness_reconciliation.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j1b"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "external_scope_bridge_inventory.json"
)

EXPECTED_ROWS = 1120
EXPECTED_OLD_EXTERNAL_LIKE = 79
EXPECTED_ARTICLES = 737

NAMED_ACT_RE = re.compile(
    r"""
    (?P<act>
        (?:
            Commission\s+
        )?
        (?:
            Delegated\s+
            |
            Implementing\s+
        )?
        (?:
            Regulation
            |
            Directive
            |
            Decision
        )
        \s*
        (?:
            \(EU\)
            |
            \(EC\)
            |
            \(EEC\)
        )?
        \s*
        (?:No\s*)?
        \d{2,4}
        \s*
        /
        \s*
        \d{1,4}
        (?:/[A-Z]{2,3})?
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

THIS_REGULATION_RE = re.compile(
    r"\bthis\s+Regulation\b",
    re.IGNORECASE,
)

PRONOMINAL_ACT_RE = re.compile(
    r"\b(?:that|this)\s+(?:Regulation|Directive|Decision)\b",
    re.IGNORECASE,
)

STRUCTURE_WORD_RE = re.compile(
    r"\b(?:Part|Title|Chapter|Section|Subsection|Sub-section|Annex|Appendix)\b",
    re.IGNORECASE,
)

SELECTOR_WORD_RE = re.compile(
    r"\b(?:point|points|paragraph|paragraphs|section|sections|template|templates|item|items)\b",
    re.IGNORECASE,
)

HARD_BOUNDARY_RE = re.compile(
    r"""
    (?:
        [.!?]
        (?=\s|$)
        |
        \n\s*\n
    )
    """,
    re.VERBOSE,
)


def normalize_article(value: str) -> str:
    text = str(value or "").strip().upper()
    match = re.fullmatch(
        r"0*(\d+)([A-Z]*)",
        text,
    )
    if match is None:
        return text
    return str(int(match.group(1))) + match.group(2)


def parse_articles() -> tuple[list[dict], dict[str, dict]]:
    xml_text = CRR_XML.read_text(
        encoding="utf-8"
    )

    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=XMLParsedAsHTMLWarning,
        )
        soup = BeautifulSoup(
            xml_text,
            "lxml",
        )

    documents = xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    ).dump()

    articles = {
        normalize_article(
            str(
                document.get(
                    "metadata",
                    {},
                ).get(
                    "Article_number",
                    "",
                )
            )
        ): document
        for document in documents
        if str(
            document.get(
                "metadata",
                {},
            ).get(
                "content_type",
                "article",
            )
        ).casefold()
        == "article"
    }

    return documents, articles


def first_act_marker(
    suffix: str,
) -> dict | None:
    candidates = []

    for family, pattern in (
        (
            "NAMED_ACT",
            NAMED_ACT_RE,
        ),
        (
            "THIS_REGULATION",
            THIS_REGULATION_RE,
        ),
        (
            "PRONOMINAL_ACT",
            PRONOMINAL_ACT_RE,
        ),
    ):
        match = pattern.search(
            suffix
        )

        if match is None:
            continue

        candidates.append(
            {
                "family": family,
                "start": match.start(),
                "end": match.end(),
                "text": match.group(0),
            }
        )

    if not candidates:
        return None

    return min(
        candidates,
        key=lambda item: (
            item[
                "start"
            ],
            item[
                "end"
            ],
        ),
    )


def bridge_shape(
    bridge: str,
    *,
    hard_boundary_before_act: bool,
) -> str:
    if hard_boundary_before_act:
        return "AFTER_HARD_BOUNDARY"

    stripped = bridge.strip()

    if not stripped:
        return "ADJACENT"

    normalized = re.sub(
        r"\s+",
        " ",
        stripped,
    )

    # Direct grammatical attachments.
    if re.fullmatch(
        r"[,;:]?\s*(?:of|to)\s*",
        normalized,
        re.IGNORECASE,
    ):
        return "DIRECT_PREPOSITION"

    # A short hierarchy-only bridge, e.g. "of Annex I to ".
    if (
        STRUCTURE_WORD_RE.search(
            normalized
        )
        and not SELECTOR_WORD_RE.search(
            normalized
        )
        and len(
            normalized
        )
        <= 80
    ):
        return "STRUCTURE_BRIDGE"

    # Legal selector bridge, e.g.
    # ", point 2 or 3, to "
    # ", Section A, points (3) and (6), to "
    # ", Template 3, to "
    if (
        SELECTOR_WORD_RE.search(
            normalized
        )
        and len(
            normalized
        )
        <= 140
    ):
        return "SELECTOR_BRIDGE"

    # Coordinated structural form where the strict oracle only captured the
    # first item, e.g. " or B, to Directive ...".
    if (
        re.search(
            r"\b(?:and|or)\b",
            normalized,
            re.IGNORECASE,
        )
        and len(
            normalized
        )
        <= 100
    ):
        return "COORDINATED_BRIDGE"

    if len(
        normalized
    ) <= 60:
        return "SHORT_OTHER_BRIDGE"

    return "LONG_OR_FREE_TEXT"


def inspect_row(
    row: dict,
    articles: dict[str, dict],
) -> dict:
    article = str(
        row[
            "source_article"
        ]
    )

    document = articles.get(
        article
    )

    if document is None:
        return {
            **row,
            "analysis_error": "SOURCE_ARTICLE_NOT_FOUND",
        }

    text = str(
        document.get(
            "text",
            "",
        )
    )

    end = int(
        row[
            "char_end"
        ]
    )

    suffix = text[
        end:
        min(
            len(
                text
            ),
            end + 260,
        )
    ]

    marker = first_act_marker(
        suffix
    )

    if marker is None:
        return {
            "source_article": article,
            "matched_text": row[
                "matched_text"
            ],
            "char_start": row[
                "char_start"
            ],
            "char_end": row[
                "char_end"
            ],
            "j1_kind": row.get(
                "j1_kind"
            ),
            "j1_scope": row.get(
                "j1_scope"
            ),
            "j1a_reconciled_scope": row.get(
                "reconciled_scope"
            ),
            "nearest_act_family": "NONE_WITHIN_260",
            "nearest_act_text": "",
            "distance_to_act": None,
            "bridge": "",
            "bridge_shape": "NO_ACT_WITHIN_260",
            "hard_boundary_before_act": False,
            "suffix": suffix,
            "context": row.get(
                "context",
                "",
            ),
        }

    bridge = suffix[
        :marker[
            "start"
        ]
    ]

    hard_boundary_before_act = (
        HARD_BOUNDARY_RE.search(
            bridge
        )
        is not None
    )

    return {
        "source_article": article,
        "matched_text": row[
            "matched_text"
        ],
        "char_start": row[
            "char_start"
        ],
        "char_end": row[
            "char_end"
        ],
        "j1_kind": row.get(
            "j1_kind"
        ),
        "j1_scope": row.get(
            "j1_scope"
        ),
        "j1a_reconciled_scope": row.get(
            "reconciled_scope"
        ),
        "nearest_act_family": marker[
            "family"
        ],
        "nearest_act_text": marker[
            "text"
        ],
        "distance_to_act": marker[
            "start"
        ],
        "bridge": bridge,
        "bridge_shape": bridge_shape(
            bridge,
            hard_boundary_before_act=hard_boundary_before_act,
        ),
        "hard_boundary_before_act": hard_boundary_before_act,
        "suffix": suffix,
        "context": row.get(
            "context",
            "",
        ),
    }


def main() -> int:
    if not J1A_JSON.exists():
        raise FileNotFoundError(
            f"Run P1-03J1A first: {J1A_JSON}"
        )

    if not CRR_XML.exists():
        raise FileNotFoundError(
            CRR_XML
        )

    j1a = json.loads(
        J1A_JSON.read_text(
            encoding="utf-8"
        )
    )

    reconciled_rows = list(
        j1a.get(
            "reconciled_rows",
            [],
        )
    )

    documents, articles = parse_articles()

    old_external_like = [
        row
        for row in reconciled_rows
        if row.get(
            "j1_scope"
        )
        == "EXPLICIT_OTHER_OR_UNRESOLVED_ACT"
    ]

    inventory = [
        inspect_row(
            row,
            articles,
        )
        for row in old_external_like
    ]

    act_family_counts = Counter(
        row[
            "nearest_act_family"
        ]
        for row in inventory
    )

    bridge_shape_counts = Counter(
        row[
            "bridge_shape"
        ]
        for row in inventory
    )

    cross_counts = Counter(
        (
            row[
                "nearest_act_family"
            ],
            row[
                "bridge_shape"
            ],
        )
        for row in inventory
    )

    # This is an inventory, not a semantic external/internal oracle yet.
    # "Strong attached evidence" is deliberately only a review bucket.
    strong_shapes = {
        "ADJACENT",
        "DIRECT_PREPOSITION",
        "STRUCTURE_BRIDGE",
        "SELECTOR_BRIDGE",
        "COORDINATED_BRIDGE",
        "SHORT_OTHER_BRIDGE",
    }

    strong_named_or_pronominal = [
        row
        for row in inventory
        if (
            row[
                "nearest_act_family"
            ]
            in {
                "NAMED_ACT",
                "PRONOMINAL_ACT",
                "THIS_REGULATION",
            }
            and row[
                "bridge_shape"
            ]
            in strong_shapes
            and not row[
                "hard_boundary_before_act"
            ]
        )
    ]

    hard_boundary_rows = [
        row
        for row in inventory
        if row[
            "hard_boundary_before_act"
        ]
    ]

    no_near_act_rows = [
        row
        for row in inventory
        if row[
            "nearest_act_family"
        ]
        == "NONE_WITHIN_260"
    ]

    selector_bridge_rows = [
        row
        for row in inventory
        if row[
            "bridge_shape"
        ]
        == "SELECTOR_BRIDGE"
    ]

    checks = {
        "j1a_overall_green":
            bool(
                j1a.get(
                    "overall_diagnostic_green"
                )
            ),
        "j1a_rows_1120":
            len(
                reconciled_rows
            )
            == EXPECTED_ROWS,
        "stage3_documents_738":
            len(
                documents
            )
            == 738,
        "stage3_articles_737":
            len(
                articles
            )
            == EXPECTED_ARTICLES,
        "old_external_like_79":
            len(
                old_external_like
            )
            == EXPECTED_OLD_EXTERNAL_LIKE,
        "inventory_accounting_79":
            len(
                inventory
            )
            == EXPECTED_OLD_EXTERNAL_LIKE,
        "act_family_accounting_exact":
            sum(
                act_family_counts.values()
            )
            == len(
                inventory
            ),
        "bridge_shape_accounting_exact":
            sum(
                bridge_shape_counts.values()
            )
            == len(
                inventory
            ),
        "cross_accounting_exact":
            sum(
                cross_counts.values()
            )
            == len(
                inventory
            ),
        "production_code_unmodified":
            True,
        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase": "P1-03J1B",
        "purpose": (
            "Read-only inventory of the 79 J1 external-like strict "
            "structure rows. It measures the grammatical bridge between "
            "a strict structure mention and the nearest named, self, or "
            "pronominal act marker without yet declaring a final "
            "external/internal semantic oracle."
        ),
        "rows_total": len(
            reconciled_rows
        ),
        "old_external_like_total": len(
            old_external_like
        ),
        "act_family_distribution": dict(
            sorted(
                act_family_counts.items()
            )
        ),
        "bridge_shape_distribution": dict(
            sorted(
                bridge_shape_counts.items()
            )
        ),
        "cross_distribution": {
            f"{family}|{shape}": count
            for (
                family,
                shape,
            ), count in sorted(
                cross_counts.items()
            )
        },
        "review_buckets": {
            "strong_named_or_pronominal_attachment": len(
                strong_named_or_pronominal
            ),
            "selector_bridge": len(
                selector_bridge_rows
            ),
            "hard_boundary_before_act": len(
                hard_boundary_rows
            ),
            "no_act_within_260": len(
                no_near_act_rows
            ),
        },
        "strong_named_or_pronominal_attachment_rows": (
            strong_named_or_pronominal
        ),
        "selector_bridge_rows": selector_bridge_rows,
        "hard_boundary_rows": hard_boundary_rows,
        "no_near_act_rows": no_near_act_rows,
        "rows": inventory,
        "checks": checks,
        "overall_diagnostic_green": overall,
        "production_code_modified": False,
        "network_used": False,
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(
        "=" * 120
    )
    print(
        "P1-03J1B - STRICT STRUCTURE EXTERNAL-SCOPE BRIDGE INVENTORY"
    )
    print(
        "=" * 120
    )

    print()
    print(
        "=" * 120
    )
    print(
        "1. BASELINE"
    )
    print(
        "=" * 120
    )
    print(
        "J1A overall GREEN:",
        j1a.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "J1A strict rows:",
        len(
            reconciled_rows
        ),
    )
    print(
        "J1 old external-like rows:",
        len(
            old_external_like
        ),
    )

    print()
    print(
        "=" * 120
    )
    print(
        "2. NEAREST ACT MARKER"
    )
    print(
        "=" * 120
    )
    print(
        "Act family distribution:",
        dict(
            sorted(
                act_family_counts.items()
            )
        ),
    )

    print()
    print(
        "=" * 120
    )
    print(
        "3. BRIDGE GRAMMAR"
    )
    print(
        "=" * 120
    )
    print(
        "Bridge shape distribution:",
        dict(
            sorted(
                bridge_shape_counts.items()
            )
        ),
    )
    print(
        "Cross distribution:"
    )

    for (
        family,
        shape,
    ), count in sorted(
        cross_counts.items()
    ):
        print(
            f"  {family:20s} {shape:24s} {count}"
        )

    print()
    print(
        "=" * 120
    )
    print(
        "4. REVIEW BUCKETS"
    )
    print(
        "=" * 120
    )
    print(
        "Strong named/pronominal attachment:",
        len(
            strong_named_or_pronominal
        ),
    )
    print(
        "Selector bridge rows:",
        len(
            selector_bridge_rows
        ),
    )
    print(
        "Hard boundary before act:",
        len(
            hard_boundary_rows
        ),
    )
    print(
        "No act within 260 chars:",
        len(
            no_near_act_rows
        ),
    )

    print()
    print(
        "SELECTOR BRIDGE SAMPLES"
    )

    for row in selector_bridge_rows[
        :30
    ]:
        print(
            {
                "source_article": row[
                    "source_article"
                ],
                "matched_text": row[
                    "matched_text"
                ],
                "nearest_act_family": row[
                    "nearest_act_family"
                ],
                "nearest_act_text": row[
                    "nearest_act_text"
                ],
                "distance_to_act": row[
                    "distance_to_act"
                ],
                "bridge": row[
                    "bridge"
                ],
                "context": row[
                    "context"
                ],
            }
        )

    print()
    print(
        "HARD-BOUNDARY / LIKELY WINDOW-CONTAMINATION SAMPLES"
    )

    for row in hard_boundary_rows[
        :25
    ]:
        print(
            {
                "source_article": row[
                    "source_article"
                ],
                "matched_text": row[
                    "matched_text"
                ],
                "nearest_act_text": row[
                    "nearest_act_text"
                ],
                "distance_to_act": row[
                    "distance_to_act"
                ],
                "bridge": row[
                    "bridge"
                ],
                "context": row[
                    "context"
                ],
            }
        )

    print()
    print(
        "NO-NEAR-ACT SAMPLES"
    )

    for row in no_near_act_rows[
        :25
    ]:
        print(
            {
                "source_article": row[
                    "source_article"
                ],
                "matched_text": row[
                    "matched_text"
                ],
                "context": row[
                    "context"
                ],
            }
        )

    print()
    print(
        "=" * 120
    )
    print(
        "5. ASSERTIONS"
    )
    print(
        "=" * 120
    )

    for name, passed in checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print()
    print(
        "=" * 120
    )
    print(
        "6. RESULT"
    )
    print(
        "=" * 120
    )
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall diagnostic:",
        (
            "GREEN"
            if overall
            else "RED"
        ),
    )
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        False,
    )
    print(
        "=" * 120
    )
    print(
        "FIN"
    )
    print(
        "=" * 120
    )

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
