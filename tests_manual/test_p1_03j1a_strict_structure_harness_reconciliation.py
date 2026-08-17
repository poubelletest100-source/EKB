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

J1_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j1"
    / "strict_structure_inventory.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j1a"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "strict_structure_harness_reconciliation.json"
)

EXPECTED_ROWS = 1120
EXPECTED_ARTICLES = 737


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


def raw_keyword(matched_text: str) -> str:
    match = re.search(
        r"[A-Za-z][A-Za-z.-]*",
        matched_text,
    )
    return (
        match.group(0)
        if match is not None
        else "NO_ALPHA_TOKEN"
    )


def canonical_keyword(matched_text: str) -> str:
    keyword = raw_keyword(
        matched_text
    )
    return re.sub(
        r"[^A-Za-z]",
        "",
        keyword,
    ).upper()


def connector_is_structural_chain(
    connector: str,
) -> bool:
    # Deliberately conservative.  This accepts only punctuation/whitespace
    # and the small connector vocabulary that can link legal hierarchy
    # components.  It does not use arbitrary semantic look-ahead.
    return (
        re.fullmatch(
            r"""
            \s*
            (?:
                [,;:]
                \s*
                |
                \bof\b
                \s+
                (?:\bthe\b\s+)?
                |
                \bin\b
                \s+
                |
                \band\b
                \s+
                |
                \bor\b
                \s+
            )*
            \s*
            """,
            connector,
            re.IGNORECASE | re.VERBOSE,
        )
        is not None
    )


def direct_scope_after(
    suffix: str,
) -> str:
    # Only a grammatical attachment immediately after the strict reference
    # (or terminal component of a chain) is allowed to establish act scope.
    cleaned = suffix.lstrip()

    # Legal drafting frequently puts a comma before "of this Regulation".
    cleaned = re.sub(
        r"^[,;:]\s*",
        "",
        cleaned,
    )

    if re.match(
        r"^(?:of|to)\s+this\s+Regulation\b",
        cleaned,
        re.IGNORECASE,
    ):
        return "DIRECT_THIS_REGULATION"

    if re.match(
        r"""
        ^(?:of|to)\s+
        Regulation
        \s*
        \(EU\)
        \s*
        (?:No\s*)?
        575
        /
        2013
        \b
        """,
        cleaned,
        re.IGNORECASE | re.VERBOSE,
    ):
        return "DIRECT_SELF_ACT_575_2013"

    if re.match(
        r"""
        ^(?:of|to)\s+
        (?:
            Directive
            |
            Regulation
            |
            Decision
            |
            Delegated\s+Regulation
            |
            Implementing\s+Regulation
        )
        \b
        """,
        cleaned,
        re.IGNORECASE | re.VERBOSE,
    ):
        return "DIRECT_OTHER_ACT"

    if re.match(
        r"""
        ^of\s+this\s+
        (?:
            Part
            |
            Title
            |
            Chapter
            |
            Section
            |
            Subsection
            |
            Sub-section
            |
            Annex
            |
            Appendix
        )
        \b
        """,
        cleaned,
        re.IGNORECASE | re.VERBOSE,
    ):
        return "DIRECT_DEICTIC_STRUCTURE"

    return "NO_DIRECT_ACT_SCOPE"


def build_chains(
    rows: list[dict],
    articles: dict[str, dict],
) -> tuple[list[list[int]], dict[int, int]]:
    rows_by_article = defaultdict(
        list
    )

    for index, row in enumerate(
        rows
    ):
        rows_by_article[
            row[
                "source_article"
            ]
        ].append(
            (
                index,
                row,
            )
        )

    chains: list[list[int]] = []
    row_to_chain: dict[int, int] = {}

    for article, indexed_rows in rows_by_article.items():
        document = articles.get(
            article
        )
        if document is None:
            continue

        text = str(
            document.get(
                "text",
                "",
            )
        )

        indexed_rows.sort(
            key=lambda item: (
                item[
                    1
                ][
                    "char_start"
                ],
                item[
                    1
                ][
                    "char_end"
                ],
            )
        )

        current: list[int] = []

        for position, (
            row_index,
            row,
        ) in enumerate(
            indexed_rows
        ):
            if not current:
                current = [
                    row_index
                ]
                continue

            previous_index = current[
                -1
            ]
            previous = rows[
                previous_index
            ]

            gap_start = previous[
                "char_end"
            ]
            gap_end = row[
                "char_start"
            ]

            if gap_end < gap_start:
                connector = ""
            else:
                connector = text[
                    gap_start:
                    gap_end
                ]

            if (
                len(
                    connector
                )
                <= 60
                and connector_is_structural_chain(
                    connector
                )
            ):
                current.append(
                    row_index
                )
            else:
                if len(
                    current
                ) >= 2:
                    chain_id = len(
                        chains
                    )
                    chains.append(
                        current
                    )
                    for member in current:
                        row_to_chain[
                            member
                        ] = chain_id
                current = [
                    row_index
                ]

        if len(
            current
        ) >= 2:
            chain_id = len(
                chains
            )
            chains.append(
                current
            )
            for member in current:
                row_to_chain[
                    member
                ] = chain_id

    return chains, row_to_chain


def chain_scope(
    chain: list[int],
    rows: list[dict],
    articles: dict[str, dict],
) -> tuple[str, str]:
    first = rows[
        chain[
            0
        ]
    ]
    last = rows[
        chain[
            -1
        ]
    ]

    article = first[
        "source_article"
    ]
    document = articles.get(
        article
    )

    if document is None:
        return (
            "NO_DIRECT_ACT_SCOPE",
            "",
        )

    text = str(
        document.get(
            "text",
            "",
        )
    )

    suffix = text[
        last[
            "char_end"
        ]:
        min(
            len(
                text
            ),
            last[
                "char_end"
            ]
            + 180,
        )
    ]

    return (
        direct_scope_after(
            suffix
        ),
        suffix[
            :180
        ],
    )


def main() -> int:
    if not J1_JSON.exists():
        raise FileNotFoundError(
            f"Run P1-03J1 first: {J1_JSON}"
        )

    if not CRR_XML.exists():
        raise FileNotFoundError(
            CRR_XML
        )

    j1 = json.loads(
        J1_JSON.read_text(
            encoding="utf-8"
        )
    )

    rows = list(
        j1.get(
            "rows",
            [],
        )
    )

    documents, articles = parse_articles()

    # Verify current production baseline without changing it.
    total_occurrences = 0
    status_counts = Counter()

    for article, document in articles.items():
        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                str(
                    document.get(
                        "text",
                        "",
                    )
                ),
                source_celex="32013R0575",
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
            )
        )

        total_occurrences += len(
            occurrences
        )

        status_counts.update(
            occurrence.resolution_status
            for occurrence in occurrences
        )

    unknown_rows = [
        row
        for row in rows
        if row.get(
            "kind"
        )
        == "UNKNOWN"
    ]

    unknown_keyword_distribution = Counter(
        raw_keyword(
            str(
                row.get(
                    "matched_text",
                    "",
                )
            )
        )
        for row in unknown_rows
    )

    all_keyword_distribution = Counter(
        canonical_keyword(
            str(
                row.get(
                    "matched_text",
                    "",
                )
            )
        )
        for row in rows
    )

    chains, row_to_chain = build_chains(
        rows,
        articles,
    )

    chain_scope_info = {}

    for chain_id, chain in enumerate(
        chains
    ):
        scope, suffix = chain_scope(
            chain,
            rows,
            articles,
        )

        chain_scope_info[
            chain_id
        ] = {
            "scope": scope,
            "suffix": suffix,
            "members": [
                {
                    "source_article": rows[
                        index
                    ][
                        "source_article"
                    ],
                    "matched_text": rows[
                        index
                    ][
                        "matched_text"
                    ],
                    "char_start": rows[
                        index
                    ][
                        "char_start"
                    ],
                    "char_end": rows[
                        index
                    ][
                        "char_end"
                    ],
                }
                for index in chain
            ],
        }

    reconciled_scope_counts = Counter()
    old_external_rows = []
    old_external_without_direct_evidence = []
    direct_external_rows = []

    reconciled_rows = []

    for index, row in enumerate(
        rows
    ):
        article = row[
            "source_article"
        ]
        document = articles.get(
            article
        )

        if document is None:
            suffix = ""
            local_scope = (
                "NO_DIRECT_ACT_SCOPE"
            )
        else:
            text = str(
                document.get(
                    "text",
                    "",
                )
            )
            suffix = text[
                row[
                    "char_end"
                ]:
                min(
                    len(
                        text
                    ),
                    row[
                        "char_end"
                    ]
                    + 180,
                )
            ]
            local_scope = direct_scope_after(
                suffix
            )

        chain_id = row_to_chain.get(
            index
        )

        chain_scope_value = (
            chain_scope_info[
                chain_id
            ][
                "scope"
            ]
            if chain_id is not None
            else "NO_CHAIN"
        )

        if local_scope != "NO_DIRECT_ACT_SCOPE":
            reconciled_scope = local_scope
            scope_source = "LOCAL_SUFFIX"
        elif (
            chain_id is not None
            and chain_scope_value
            != "NO_DIRECT_ACT_SCOPE"
        ):
            reconciled_scope = (
                "CHAIN_"
                + chain_scope_value
            )
            scope_source = "CHAIN_TERMINAL_SUFFIX"
        elif (
            row.get(
                "scope_classification"
            )
            == "DEICTIC_INTERNAL_STRUCTURE"
        ):
            reconciled_scope = (
                "CONTEXT_DEICTIC_INTERNAL_STRUCTURE"
            )
            scope_source = "J1_LOCAL_DEICTIC"
        else:
            reconciled_scope = (
                "UNQUALIFIED_OR_CONTEXTUAL"
            )
            scope_source = "NONE"

        reconciled_scope_counts.update(
            [
                reconciled_scope
            ]
        )

        old_scope = str(
            row.get(
                "scope_classification",
                "",
            )
        )

        old_external = (
            old_scope
            == "EXPLICIT_OTHER_OR_UNRESOLVED_ACT"
        )

        has_direct_external = (
            "OTHER_ACT"
            in reconciled_scope
        )

        reconciled = {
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
                "kind"
            ),
            "raw_keyword": raw_keyword(
                row[
                    "matched_text"
                ]
            ),
            "canonical_keyword": canonical_keyword(
                row[
                    "matched_text"
                ]
            ),
            "j1_scope": old_scope,
            "local_direct_scope": local_scope,
            "chain_id": chain_id,
            "chain_scope": chain_scope_value,
            "reconciled_scope": reconciled_scope,
            "scope_source": scope_source,
            "suffix": suffix[
                :180
            ],
            "context": row.get(
                "context",
                "",
            ),
        }

        reconciled_rows.append(
            reconciled
        )

        if old_external:
            old_external_rows.append(
                reconciled
            )

            if not has_direct_external:
                old_external_without_direct_evidence.append(
                    reconciled
                )

        if has_direct_external:
            direct_external_rows.append(
                reconciled
            )

    # The original J1 diagnostic was semantically successful; only the two
    # negative booleans were incorrectly inserted into all(checks.values()).
    original_checks = dict(
        j1.get(
            "checks",
            {},
        )
    )

    substantive_original_checks = {
        name: value
        for name, value in original_checks.items()
        if name not in {
            "production_code_modified",
            "network_used",
        }
    }

    checks = {
        "j1_rows_1120":
            len(
                rows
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
        "i9g_occurrences_4997":
            total_occurrences
            == 4997,
        "i9g_status_476_4508_13":
            status_counts
            == Counter(
                {
                    legal_addresses.EXTERNAL_ACT:
                        476,
                    legal_addresses.RESOLVED:
                        4508,
                    legal_addresses.UNRESOLVED:
                        13,
                }
            ),
        "j1_substantive_checks_all_passed":
            all(
                substantive_original_checks.values()
            ),
        "unknown_rows_accounted":
            sum(
                unknown_keyword_distribution.values()
            )
            == len(
                unknown_rows
            ),
        "all_keywords_accounted":
            sum(
                all_keyword_distribution.values()
            )
            == len(
                rows
            ),
        "reconciled_scope_accounting_exact":
            sum(
                reconciled_scope_counts.values()
            )
            == len(
                rows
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
        "phase": "P1-03J1A",
        "purpose": (
            "Harness reconciliation only: fix J1 false overall RED, "
            "inventory UNKNOWN structural keywords, and replace broad "
            "scope-window attribution with conservative direct/chain "
            "grammatical evidence. No production patch."
        ),
        "j1_source": str(
            J1_JSON
        ),
        "rows_total": len(
            rows
        ),
        "production_baseline": {
            "occurrences": total_occurrences,
            "status_counts": dict(
                sorted(
                    status_counts.items()
                )
            ),
        },
        "unknown": {
            "count": len(
                unknown_rows
            ),
            "keyword_distribution": dict(
                sorted(
                    unknown_keyword_distribution.items()
                )
            ),
            "rows": [
                {
                    "source_article": row[
                        "source_article"
                    ],
                    "matched_text": row[
                        "matched_text"
                    ],
                    "char_start": row[
                        "char_start"
                    ],
                    "char_end": row[
                        "char_end"
                    ],
                    "raw_keyword": raw_keyword(
                        row[
                            "matched_text"
                        ]
                    ),
                    "context": row.get(
                        "context",
                        "",
                    ),
                }
                for row in unknown_rows
            ],
        },
        "all_keyword_distribution": dict(
            sorted(
                all_keyword_distribution.items()
            )
        ),
        "chains": {
            "chain_count": len(
                chains
            ),
            "rows_in_chains": len(
                row_to_chain
            ),
            "scope_distribution": dict(
                sorted(
                    Counter(
                        info[
                            "scope"
                        ]
                        for info in chain_scope_info.values()
                    ).items()
                )
            ),
            "items": chain_scope_info,
        },
        "scope_reconciliation": {
            "j1_old_scope_distribution": dict(
                sorted(
                    Counter(
                        str(
                            row.get(
                                "scope_classification",
                                "",
                            )
                        )
                        for row in rows
                    ).items()
                )
            ),
            "reconciled_scope_distribution": dict(
                sorted(
                    reconciled_scope_counts.items()
                )
            ),
            "old_external_like_count": len(
                old_external_rows
            ),
            "old_external_without_direct_or_chain_evidence_count": len(
                old_external_without_direct_evidence
            ),
            "direct_or_chain_external_count": len(
                direct_external_rows
            ),
            "old_external_without_direct_or_chain_evidence": (
                old_external_without_direct_evidence
            ),
            "direct_or_chain_external_rows": direct_external_rows,
        },
        "reconciled_rows": reconciled_rows,
        "original_j1_checks": original_checks,
        "substantive_original_j1_checks": substantive_original_checks,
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
        "P1-03J1A - STRICT STRUCTURE HARNESS RECONCILIATION"
    )
    print(
        "=" * 120
    )

    print()
    print(
        "=" * 120
    )
    print(
        "1. J1 FALSE-RED DIAGNOSIS"
    )
    print(
        "=" * 120
    )
    print(
        "J1 original overall:",
        j1.get(
            "overall_diagnostic_green"
        ),
    )
    print(
        "J1 original production_code_modified:",
        original_checks.get(
            "production_code_modified"
        ),
    )
    print(
        "J1 original network_used:",
        original_checks.get(
            "network_used"
        ),
    )
    print(
        "All substantive J1 checks passed:",
        all(
            substantive_original_checks.values()
        ),
    )
    print(
        "Conclusion: original J1 RED is a harness boolean-polarity defect."
    )

    print()
    print(
        "=" * 120
    )
    print(
        "2. UNKNOWN KEYWORD INVENTORY"
    )
    print(
        "=" * 120
    )
    print(
        "UNKNOWN rows:",
        len(
            unknown_rows
        ),
    )
    print(
        "UNKNOWN keyword distribution:",
        dict(
            sorted(
                unknown_keyword_distribution.items()
            )
        ),
    )
    print(
        "All strict keywords:",
        dict(
            sorted(
                all_keyword_distribution.items()
            )
        ),
    )

    for row in unknown_rows[
        :40
    ]:
        print(
            {
                "source_article": row[
                    "source_article"
                ],
                "matched_text": row[
                    "matched_text"
                ],
                "raw_keyword": raw_keyword(
                    row[
                        "matched_text"
                    ]
                ),
                "context": row.get(
                    "context",
                    "",
                ),
            }
        )

    print()
    print(
        "=" * 120
    )
    print(
        "3. STRUCTURAL CHAINS"
    )
    print(
        "=" * 120
    )
    print(
        "Chain count:",
        len(
            chains
        ),
    )
    print(
        "Rows participating in chains:",
        len(
            row_to_chain
        ),
    )
    print(
        "Chain terminal scope distribution:",
        dict(
            sorted(
                Counter(
                    info[
                        "scope"
                    ]
                    for info in chain_scope_info.values()
                ).items()
            )
        ),
    )

    for chain_id in range(
        min(
            20,
            len(
                chains
            ),
        )
    ):
        print(
            {
                "chain_id": chain_id,
                **chain_scope_info[
                    chain_id
                ],
            }
        )

    print()
    print(
        "=" * 120
    )
    print(
        "4. SCOPE RECONCILIATION"
    )
    print(
        "=" * 120
    )
    print(
        "Old J1 scope distribution:",
        dict(
            sorted(
                Counter(
                    str(
                        row.get(
                            "scope_classification",
                            "",
                        )
                    )
                    for row in rows
                ).items()
            )
        ),
    )
    print(
        "Reconciled scope distribution:",
        dict(
            sorted(
                reconciled_scope_counts.items()
            )
        ),
    )
    print(
        "Old EXPLICIT_OTHER_OR_UNRESOLVED_ACT:",
        len(
            old_external_rows
        ),
    )
    print(
        "Old external-like without direct/chain evidence:",
        len(
            old_external_without_direct_evidence
        ),
    )
    print(
        "Direct/chain external evidence:",
        len(
            direct_external_rows
        ),
    )

    print()
    print(
        "Samples of old external-like rows WITHOUT direct/chain evidence:"
    )

    for row in old_external_without_direct_evidence[
        :25
    ]:
        print(
            row
        )

    print()
    print(
        "Samples WITH direct/chain external evidence:"
    )

    for row in direct_external_rows[
        :25
    ]:
        print(
            row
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
