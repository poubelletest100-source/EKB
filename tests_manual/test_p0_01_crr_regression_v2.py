from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
import warnings
from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.xml_parser as current_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)

BACKUP_PARSER = ROOT / "modules" / "xml_parser.py.bak_p0_01"

OUT_DIR = ROOT / "tests_manual" / "test_p0_01"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_JSON = OUT_DIR / "crr_regression_summary.json"
ARTICLE_CSV = OUT_DIR / "crr_article_regression.csv"


EXPECTED_ACTIVE_AUTONOMOUS = 737

EXPECTED_STALE_REMOVED = {
    "099",
    "100",
    "101",
    "165",
    "186",
    "187",
    "188",
    "240",
    "241",
    "362",
    "363",
    "364",
    "365",
    "366",
    "367",
    "368",
    "369",
    "370",
    "371",
    "372",
    "373",
    "374",
    "375",
    "376",
    "377",
    "404",
    "405",
    "406",
    "407",
    "408",
    "409",
    "410",
}

EXPECTED_CHANGED_ACTIVE = {
    "092A",
    "510",
}

FORBIDDEN_SIGNATURES = {
    "092A": [
        "Article 45d(4) or 45h(2)",
    ],
    "510": [
        "By 28 June 2025",
        "Article 428v",
    ],
}

# The current EKB corpus contract intentionally excludes NOTE/footnote text.
# The raw XML oracle must therefore compare like-for-like content while still
# consuming any processing instructions nested inside excluded structures.
ORACLE_EXCLUDED_TAGS = {
    "NOTE",
}


PI_ATTR_RE = re.compile(
    r"""([A-Za-z_][A-Za-z0-9_.:-]*)\s*=\s*(["'])(.*?)\2""",
    re.DOTALL,
)

ARTICLE_ID_RE = re.compile(
    r"(\d+)([A-Za-z]?)$"
)


def normalize_article_id(value: object) -> str:
    """Normalize an article identifier while preserving suffix semantics."""
    raw = str(value or "").strip()

    match = ARTICLE_ID_RE.search(raw)
    if not match:
        return raw.upper()

    number, suffix = match.groups()

    return f"{int(number):03d}{suffix.upper()}"


def normalize_alnum(value: str) -> str:
    """Normalize text for lexical-content comparison.

    Whitespace and punctuation are intentionally ignored. Letter and digit
    order is preserved.
    """
    return "".join(
        character.casefold()
        for character in str(value)
        if character.isalnum()
    )


def load_backup_parser(path: Path):
    """Load the pre-P0 parser backup as an isolated Python module."""
    if not path.exists():
        raise FileNotFoundError(
            f"Backup parser not found: {path}"
        )

    module_name = "xml_parser_before_p0_01"

    loader = importlib.machinery.SourceFileLoader(
        module_name,
        str(path),
    )

    spec = importlib.util.spec_from_loader(
        module_name,
        loader,
    )

    if spec is None:
        raise RuntimeError(
            "Could not build an import specification for the backup parser."
        )

    module = importlib.util.module_from_spec(
        spec
    )

    loader.exec_module(
        module
    )

    return module


def parse_pi_attributes(text: str) -> Dict[str, str]:
    """Parse PI attributes independently from the production parser."""
    return {
        key.upper(): value
        for key, _quote, value in PI_ATTR_RE.findall(
            text or ""
        )
    }


class OracleModificationStack:
    """Independent FORMEX modification-state oracle.

    This oracle intentionally does not reuse FormexModificationState from
    production code. T22a3 already proved that the CRR modification stream is
    balanced and LIFO, therefore this independent implementation can safely
    use top-of-stack close semantics.
    """

    def __init__(self) -> None:
        self.stack: List[Dict[str, str]] = []
        self.open_count = 0
        self.close_count = 0
        self.action_counts: Counter[str] = Counter()
        self.max_depth = 0
        self.errors: List[str] = []

    @property
    def deleted(self) -> bool:
        """Return whether any currently open frame is DELETED."""
        return any(
            frame.get("ACTION", "").upper() == "DELETED"
            for frame in self.stack
        )

    def consume(
        self,
        target: str,
        text: str,
    ) -> None:
        target = str(target or "").upper()

        if target == "CLG.MDFO":
            attributes = parse_pi_attributes(
                text
            )

            self.stack.append(
                attributes
            )

            self.open_count += 1

            action = attributes.get(
                "ACTION",
                "",
            ).upper()

            if action:
                self.action_counts[
                    action
                ] += 1

            self.max_depth = max(
                self.max_depth,
                len(self.stack),
            )

            return

        if target != "CLG.MDFC":
            return

        self.close_count += 1

        if not self.stack:
            self.errors.append(
                "Unexpected CLG.MDFC without an open frame."
            )
            return

        self.stack.pop()

    def validate(self) -> None:
        """Fail when the independent oracle sees an inconsistent stream."""
        if self.stack:
            self.errors.append(
                f"{len(self.stack)} FORMEX modification frame(s) remain open."
            )

        if self.errors:
            raise AssertionError(
                "Independent FORMEX oracle is inconsistent: "
                + " ".join(
                    self.errors
                )
            )


def build_active_xml_oracle(
    xml_path: Path,
) -> Tuple[
    Dict[str, str],
    Dict[str, str],
    Dict[str, str],
    Dict[str, int],
]:
    """Build independent active Article text views from raw FORMEX XML.

    Three article-level views are returned:

    - scoped_text: active text aligned with the current EKB corpus contract;
      visible text inside intentionally excluded NOTE structures is omitted.
    - full_text: all active XML text, including intentionally excluded NOTE
      content. This is diagnostic only and must not be used as the product
      acceptance oracle.
    - excluded_text: active text found only inside excluded structures.

    Processing instructions are always consumed, including those nested under
    excluded structures, because they belong to the global FORMEX modification
    stream.

    Nested ARTICLE elements remain textual content of their outer autonomous
    Article and are not promoted to standalone articles.
    """
    parser = etree.XMLParser(
        recover=False,
        huge_tree=True,
        remove_blank_text=False,
    )

    tree = etree.parse(
        str(xml_path),
        parser,
    )

    root = tree.getroot()

    state = OracleModificationStack()

    scoped_parts: Dict[str, List[str]] = {}
    full_parts: Dict[str, List[str]] = {}
    excluded_parts: Dict[str, List[str]] = {}

    current_article: Optional[str] = None
    article_depth = 0

    raw_article_count = 0
    active_autonomous_ids: List[str] = []
    deleted_autonomous_ids: List[str] = []
    nested_article_count = 0

    def append_text(
        text: Optional[str],
        *,
        include_in_scope: bool,
    ) -> None:
        if (
            current_article is None
            or state.deleted
            or not text
        ):
            return

        full_parts.setdefault(
            current_article,
            [],
        ).append(
            text
        )

        if include_in_scope:
            scoped_parts.setdefault(
                current_article,
                [],
            ).append(
                text
            )
        else:
            excluded_parts.setdefault(
                current_article,
                [],
            ).append(
                text
            )

    def visit(
        node,
        *,
        parent_in_scope: bool = True,
    ) -> None:
        nonlocal current_article
        nonlocal article_depth
        nonlocal raw_article_count
        nonlocal nested_article_count

        if isinstance(
            node,
            etree._ProcessingInstruction,
        ):
            state.consume(
                node.target,
                node.text or "",
            )
            return

        if not isinstance(
            node.tag,
            str,
        ):
            return

        local_name = etree.QName(
            node
        ).localname.upper()

        node_in_scope = (
            parent_in_scope
            and local_name not in ORACLE_EXCLUDED_TAGS
        )

        is_article = (
            local_name == "ARTICLE"
        )

        previous_article = current_article
        previous_article_depth = article_depth

        if is_article:
            raw_article_count += 1

            identifier = normalize_article_id(
                node.attrib.get(
                    "IDENTIFIER",
                    node.attrib.get(
                        "identifier",
                        "",
                    ),
                )
            )

            if current_article is None:
                if state.deleted:
                    deleted_autonomous_ids.append(
                        identifier
                    )
                else:
                    current_article = identifier
                    article_depth = 1

                    active_autonomous_ids.append(
                        identifier
                    )

                    scoped_parts.setdefault(
                        identifier,
                        [],
                    )

                    full_parts.setdefault(
                        identifier,
                        [],
                    )
            else:
                nested_article_count += 1
                article_depth += 1

        append_text(
            node.text,
            include_in_scope=node_in_scope,
        )

        for child in node:
            if isinstance(
                child,
                etree._ProcessingInstruction,
            ):
                state.consume(
                    child.target,
                    child.text or "",
                )
            else:
                visit(
                    child,
                    parent_in_scope=node_in_scope,
                )

            # child.tail belongs to the current parent element, not to the
            # child itself. Therefore its scope follows node_in_scope.
            append_text(
                child.tail,
                include_in_scope=node_in_scope,
            )

        if is_article:
            current_article = previous_article
            article_depth = previous_article_depth

    visit(
        root
    )

    state.validate()

    scoped_text = {
        article_id: "".join(parts)
        for article_id, parts in scoped_parts.items()
    }

    full_text = {
        article_id: "".join(parts)
        for article_id, parts in full_parts.items()
    }

    excluded_text = {
        article_id: "".join(parts)
        for article_id, parts in excluded_parts.items()
        if "".join(parts)
    }

    stats = {
        "raw_articles":
            raw_article_count,

        "active_autonomous_articles":
            len(
                set(
                    active_autonomous_ids
                )
            ),

        "deleted_autonomous_articles":
            len(
                set(
                    deleted_autonomous_ids
                )
            ),

        "nested_articles":
            nested_article_count,

        "pi_open":
            state.open_count,

        "pi_close":
            state.close_count,

        "deleted_actions":
            state.action_counts.get(
                "DELETED",
                0,
            ),

        "replaced_actions":
            state.action_counts.get(
                "REPLACED",
                0,
            ),

        "inserted_actions":
            state.action_counts.get(
                "INSERTED",
                0,
            ),

        "max_modification_depth":
            state.max_depth,

        "articles_with_excluded_note_text":
            len(
                excluded_text
            ),
    }

    return (
        scoped_text,
        full_text,
        excluded_text,
        stats,
    )


def parse_with_module(
    module,
    xml_text: str,
    source_file: str,
) -> Tuple[Dict[str, str], Dict[str, int]]:
    """Run one xml_parser module and return standalone Article documents."""
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            category=XMLParsedAsHTMLWarning,
        )

        soup = BeautifulSoup(
            xml_text,
            "lxml",
        )

    document = module.RegDocument(
        soup,
        source_file=source_file,
    )

    dumped = document.dump()

    article_texts: Dict[str, str] = {}

    content_type_counts: Counter[str] = Counter()

    duplicate_article_ids: List[str] = []

    for item in dumped:
        metadata = dict(
            item.get(
                "metadata",
                {},
            )
        )

        content_type = str(
            metadata.get(
                "content_type",
                "article",
            )
        ).casefold()

        content_type_counts[
            content_type
        ] += 1

        if content_type in {
            "annex",
            "preamble",
        }:
            continue

        article_id = normalize_article_id(
            metadata.get(
                "Article_number",
                "",
            )
        )

        if article_id in article_texts:
            duplicate_article_ids.append(
                article_id
            )

        article_texts[
            article_id
        ] = str(
            item.get(
                "text",
                "",
            )
        )

    stats = {
        "dumped_objects":
            len(
                dumped
            ),

        "article_objects":
            len(
                article_texts
            ),

        "duplicate_article_ids":
            len(
                duplicate_article_ids
            ),

        "preamble_objects":
            content_type_counts.get(
                "preamble",
                0,
            ),

        "annex_objects":
            content_type_counts.get(
                "annex",
                0,
            ),
    }

    return article_texts, stats


def main() -> int:
    print("=" * 120)
    print("P0-01 - CRR REAL-PARSER REGRESSION TEST")
    print("=" * 120)

    if not CRR_XML.exists():
        print(
            f"ERROR: CRR XML not found: {CRR_XML}"
        )
        return 2

    if not BACKUP_PARSER.exists():
        print(
            f"ERROR: backup parser not found: {BACKUP_PARSER}"
        )
        return 2

    print()
    print("CRR XML       :", CRR_XML)
    print("Current parser:", Path(current_parser.__file__).resolve())
    print("Backup parser :", BACKUP_PARSER)

    xml_text = CRR_XML.read_text(
        encoding="utf-8"
    )

    backup_parser = load_backup_parser(
        BACKUP_PARSER
    )

    print()
    print("=" * 120)
    print("1. INDEPENDENT RAW-FORMEX ORACLE")
    print("=" * 120)

    (
        oracle_texts,
        oracle_full_texts,
        oracle_excluded_texts,
        oracle_stats,
    ) = build_active_xml_oracle(
        CRR_XML
    )

    for key, value in oracle_stats.items():
        print(
            f"{key}: {value}"
        )

    print(
        "Articles with intentionally excluded NOTE text:",
        sorted(
            oracle_excluded_texts
        ),
    )

    oracle_ids = set(
        oracle_texts
    )

    print()
    print("=" * 120)
    print("2. BEFORE / AFTER PARSER OUTPUT")
    print("=" * 120)

    before_texts, before_stats = parse_with_module(
        backup_parser,
        xml_text,
        CRR_XML.name,
    )

    after_texts, after_stats = parse_with_module(
        current_parser,
        xml_text,
        CRR_XML.name,
    )

    before_ids = set(
        before_texts
    )

    after_ids = set(
        after_texts
    )

    print("Before:", before_stats)
    print("After :", after_stats)

    removed_ids = sorted(
        before_ids
        - after_ids
    )

    added_ids = sorted(
        after_ids
        - before_ids
    )

    missing_active = sorted(
        oracle_ids
        - after_ids
    )

    unexpected_after = sorted(
        after_ids
        - oracle_ids
    )

    print()
    print("Removed before -> after:", removed_ids)
    print("Added before -> after  :", added_ids)
    print("Missing active articles :", missing_active)
    print("Unexpected after articles:", unexpected_after)

    print()
    print("=" * 120)
    print("3. ACTIVE ARTICLE TEXT REGRESSION")
    print("=" * 120)

    shared_active_ids = sorted(
        oracle_ids
        & before_ids
        & after_ids
    )

    exact_changed = sorted(
        article_id
        for article_id in shared_active_ids
        if before_texts[
            article_id
        ] != after_texts[
            article_id
        ]
    )

    alnum_mismatches_after_vs_oracle = sorted(
        article_id
        for article_id in oracle_ids
        if (
            article_id in after_texts
            and normalize_alnum(
                after_texts[
                    article_id
                ]
            )
            != normalize_alnum(
                oracle_texts[
                    article_id
                ]
            )
        )
    )

    full_oracle_mismatches = sorted(
        article_id
        for article_id in oracle_ids
        if (
            article_id in after_texts
            and normalize_alnum(
                after_texts[
                    article_id
                ]
            )
            != normalize_alnum(
                oracle_full_texts[
                    article_id
                ]
            )
        )
    )

    print(
        "Shared active articles:",
        len(
            shared_active_ids
        ),
    )

    print(
        "Exact text changed before -> after:",
        exact_changed,
    )

    print(
        "After vs scoped active oracle alnum mismatches:",
        alnum_mismatches_after_vs_oracle,
    )

    print(
        "After vs full raw oracle mismatches (diagnostic only):",
        full_oracle_mismatches,
    )

    print(
        "Excluded NOTE-text article ids:",
        sorted(
            oracle_excluded_texts
        ),
    )

    print()
    print("=" * 120)
    print("4. KNOWN DELETED SIGNATURES")
    print("=" * 120)

    signature_results: Dict[str, Dict[str, bool]] = {}

    for article_id, signatures in FORBIDDEN_SIGNATURES.items():
        article_text = after_texts.get(
            article_id,
            "",
        )

        signature_results[
            article_id
        ] = {}

        for signature in signatures:
            absent = (
                signature
                not in article_text
            )

            signature_results[
                article_id
            ][
                signature
            ] = absent

            print(
                f"Article {article_id} | absent={absent} | {signature}"
            )

    print()
    print("=" * 120)
    print("5. ARTICLE-BY-ARTICLE AUDIT")
    print("=" * 120)

    rows = []

    all_ids = sorted(
        oracle_ids
        | before_ids
        | after_ids
    )

    for article_id in all_ids:
        oracle_present = (
            article_id
            in oracle_ids
        )

        before_present = (
            article_id
            in before_ids
        )

        after_present = (
            article_id
            in after_ids
        )

        before_after_exact_same = (
            before_present
            and after_present
            and before_texts[
                article_id
            ]
            == after_texts[
                article_id
            ]
        )

        after_oracle_alnum_same = (
            oracle_present
            and after_present
            and normalize_alnum(
                after_texts[
                    article_id
                ]
            )
            == normalize_alnum(
                oracle_texts[
                    article_id
                ]
            )
        )

        if oracle_present and after_present:
            status = (
                "ACTIVE_OK"
                if after_oracle_alnum_same
                else "ACTIVE_TEXT_MISMATCH"
            )
        elif oracle_present and not after_present:
            status = "ACTIVE_MISSING"
        elif not oracle_present and after_present:
            status = "UNEXPECTED_PRESENT"
        elif before_present and not after_present:
            status = "REMOVED"
        else:
            status = "OTHER"

        rows.append(
            {
                "article_id":
                    article_id,

                "oracle_active":
                    oracle_present,

                "before_present":
                    before_present,

                "after_present":
                    after_present,

                "before_after_exact_same":
                    before_after_exact_same,

                "after_oracle_alnum_same":
                    after_oracle_alnum_same,

                "status":
                    status,
            }
        )

    import csv

    with ARTICLE_CSV.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "article_id",
                "oracle_active",
                "before_present",
                "after_present",
                "before_after_exact_same",
                "after_oracle_alnum_same",
                "status",
            ],
        )

        writer.writeheader()
        writer.writerows(
            rows
        )

    print(
        "Article audit CSV:",
        ARTICLE_CSV,
    )

    print()
    print("=" * 120)
    print("6. ASSERTIONS")
    print("=" * 120)

    checks = {
        "oracle_raw_articles_790":
            oracle_stats[
                "raw_articles"
            ]
            == 790,

        "oracle_active_autonomous_737":
            oracle_stats[
                "active_autonomous_articles"
            ]
            == EXPECTED_ACTIVE_AUTONOMOUS,

        "oracle_deleted_49":
            oracle_stats[
                "deleted_autonomous_articles"
            ]
            == 49,

        "oracle_nested_4":
            oracle_stats[
                "nested_articles"
            ]
            == 4,

        "oracle_pi_balanced_1096":
            (
                oracle_stats[
                    "pi_open"
                ]
                == 1096
                and oracle_stats[
                    "pi_close"
                ]
                == 1096
            ),

        "oracle_deleted_actions_70":
            oracle_stats[
                "deleted_actions"
            ]
            == 70,

        "oracle_replaced_actions_739":
            oracle_stats[
                "replaced_actions"
            ]
            == 739,

        "oracle_inserted_actions_287":
            oracle_stats[
                "inserted_actions"
            ]
            == 287,

        "oracle_max_depth_4":
            oracle_stats[
                "max_modification_depth"
            ]
            == 4,

        "before_article_objects_769":
            before_stats[
                "article_objects"
            ]
            == 769,

        "after_article_objects_737":
            after_stats[
                "article_objects"
            ]
            == 737,

        "after_no_duplicate_article_ids":
            after_stats[
                "duplicate_article_ids"
            ]
            == 0,

        "removed_exactly_32_known_stale_articles":
            set(
                removed_ids
            )
            == EXPECTED_STALE_REMOVED,

        "no_active_article_missing":
            not missing_active,

        "no_unexpected_article_after_fix":
            not unexpected_after,

        "only_92A_and_510_changed_among_shared_active":
            set(
                exact_changed
            )
            == EXPECTED_CHANGED_ACTIVE,

        "all_737_after_articles_match_scoped_active_oracle_alnum":
            not alnum_mismatches_after_vs_oracle,

        "full_oracle_mismatches_are_explained_by_excluded_note_text":
            set(
                full_oracle_mismatches
            )
            == set(
                oracle_excluded_texts
            ),

        "all_known_deleted_signatures_absent":
            all(
                absent
                for article_results in signature_results.values()
                for absent in article_results.values()
            ),
    }

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    summary = {
        "crr_xml":
            str(
                CRR_XML
            ),

        "current_parser":
            str(
                Path(
                    current_parser.__file__
                ).resolve()
            ),

        "backup_parser":
            str(
                BACKUP_PARSER
            ),

        "oracle_stats":
            oracle_stats,

        "before_stats":
            before_stats,

        "after_stats":
            after_stats,

        "removed_ids":
            removed_ids,

        "added_ids":
            added_ids,

        "missing_active":
            missing_active,

        "unexpected_after":
            unexpected_after,

        "exact_changed_active_before_after":
            exact_changed,

        "alnum_mismatches_after_vs_scoped_oracle":
            alnum_mismatches_after_vs_oracle,

        "full_oracle_mismatches_diagnostic":
            full_oracle_mismatches,

        "articles_with_intentionally_excluded_note_text":
            sorted(
                oracle_excluded_texts
            ),

        "signature_results":
            signature_results,

        "checks":
            checks,

        "overall_green":
            overall,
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
    print("7. RESULT")
    print("=" * 120)

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Overall:",
        "GREEN"
        if overall
        else "RED",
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
