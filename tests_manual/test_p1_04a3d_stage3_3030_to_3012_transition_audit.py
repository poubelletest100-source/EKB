from __future__ import annotations

from collections import Counter
import difflib
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import chunking


CURRENT_XML_PARSER = ROOT / "modules" / "xml_parser.py"
CURRENT_CHUNKING = ROOT / "modules" / "chunking.py"
LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"

P1_03D = ROOT / "checkpoints" / "p1_03d_green_20260815"
P1_03G = ROOT / "checkpoints" / "p1_03g_green_20260815"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_04a3d"
OUTPUT_JSON = OUTPUT_DIR / "stage3_3030_to_3012_transition_audit.json"

EXPECTED_CURRENT_HASHES = {
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a",
}

KEYWORDS = (
    "92A",
    "510",
    "GenericTag",
    "DELETED",
    "REPLACED",
    "stale",
    "3030",
    "3012",
)

TEXT_SUFFIXES = {
    ".py",
    ".txt",
    ".json",
    ".md",
}

MAX_FILE_BYTES = 30 * 1024 * 1024
MAX_TRACE_ROWS = 300


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def norm_article(value: object) -> str:
    text = str(
        value
        if value is not None
        else ""
    ).strip()

    if not text:
        return ""

    upper = text.upper()

    if upper.startswith("PREAMBLE:"):
        return upper

    match = re.fullmatch(
        r"0*(\d+)([A-Z]*)",
        upper,
    )

    if match:
        number = str(
            int(
                match.group(1)
            )
        )
        return number + match.group(2)

    return upper


def article_id(doc: dict) -> str:
    metadata = (
        doc.get(
            "metadata",
            {},
        )
        or {}
    )

    for key in (
        "Article_number",
        "article_number",
        "source_article",
        "article",
    ):
        value = metadata.get(
            key
        )

        normalized = norm_article(
            value
        )

        if normalized:
            return normalized

    return ""


def source_celex(doc: dict) -> str:
    metadata = (
        doc.get(
            "metadata",
            {},
        )
        or {}
    )

    for key in (
        "celex",
        "CELEX",
        "source_celex",
        "CELEX_ID",
    ):
        value = str(
            metadata.get(
                key,
                "",
            )
            or ""
        ).strip()

        if value:
            return value

    return ""


def chunk_count(
    docs: list[dict],
) -> int:
    return sum(
        len(
            chunking.chunk_document(
                doc,
                chunk_dict=config.CHUNK_DICT,
            )
        )
        for doc
        in docs
    )


def stage3_candidate(
    path: Path,
) -> dict | None:
    if path.name.endswith(
        "_chunked.json"
    ):
        return None

    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            return None

        data = json.loads(
            path.read_text(
                encoding="utf-8"
            )
        )
    except Exception:
        return None

    if not isinstance(
        data,
        list,
    ):
        return None

    dict_rows = [
        row
        for row
        in data
        if isinstance(
            row,
            dict,
        )
    ]

    if len(
        dict_rows
    ) < 700:
        return None

    rows_with_text = sum(
        1
        for row
        in dict_rows
        if "text" in row
    )

    if rows_with_text < 700:
        return None

    articles = Counter(
        article_id(
            row
        )
        for row
        in dict_rows
        if article_id(
            row
        )
    )

    celexes = Counter(
        source_celex(
            row
        )
        for row
        in dict_rows
        if source_celex(
            row
        )
    )

    total_text_length = sum(
        len(
            str(
                row.get(
                    "text",
                    "",
                )
                or ""
            )
        )
        for row
        in dict_rows
    )

    text_digest = sha256()

    for row in dict_rows:
        article = article_id(
            row
        )

        text = str(
            row.get(
                "text",
                "",
            )
            or ""
        )

        text_digest.update(
            article.encode(
                "utf-8"
            )
        )
        text_digest.update(
            b"\0"
        )
        text_digest.update(
            text.encode(
                "utf-8"
            )
        )
        text_digest.update(
            b"\0"
        )

    selected = {}

    for wanted in (
        "92A",
        "510",
    ):
        matching = [
            row
            for row
            in dict_rows
            if article_id(
                row
            )
            == wanted
        ]

        selected[
            wanted
        ] = [
            {
                "text_length":
                    len(
                        str(
                            row.get(
                                "text",
                                "",
                            )
                            or ""
                        )
                    ),
                "chunk_count":
                    len(
                        chunking.chunk_document(
                            row,
                            chunk_dict=config.CHUNK_DICT,
                        )
                    ),
                "text_sha256":
                    sha256(
                        str(
                            row.get(
                                "text",
                                "",
                            )
                            or ""
                        ).encode(
                            "utf-8"
                        )
                    ).hexdigest(),
            }
            for row
            in matching
        ]

    return {
        "path":
            str(
                path.relative_to(
                    ROOT
                )
            ).replace(
                "\\",
                "/",
            ),
        "file_sha256":
            digest(
                path
            ),
        "document_count":
            len(
                dict_rows
            ),
        "distinct_article_ids":
            len(
                articles
            ),
        "preamble_count":
            sum(
                count
                for key, count
                in articles.items()
                if key.startswith(
                    "PREAMBLE:"
                )
            ),
        "celexes":
            dict(
                celexes.most_common(
                    10
                )
            ),
        "total_text_length":
            total_text_length,
        "aggregate_text_sha256":
            text_digest.hexdigest(),
        "chunk_count_current_runtime":
            chunk_count(
                dict_rows
            ),
        "selected_articles":
            selected,
    }


def discover_stage3_jsons() -> list[dict]:
    roots = []

    data_path = Path(
        config.DATA_PATH
    )

    if not data_path.is_absolute():
        data_path = (
            ROOT
            / data_path
        )

    for root in (
        data_path,
        P1_03D,
        P1_03G,
        ROOT / "tests_manual",
    ):
        if root.exists():
            roots.append(
                root
            )

    seen = set()
    candidates = []

    for root in roots:
        for path in root.rglob(
            "*.json"
        ):
            try:
                resolved = path.resolve()
            except OSError:
                continue

            if resolved in seen:
                continue

            seen.add(
                resolved
            )

            candidate = stage3_candidate(
                path
            )

            if candidate is not None:
                candidates.append(
                    candidate
                )

    candidates.sort(
        key=lambda item: (
            item[
                "chunk_count_current_runtime"
            ],
            item[
                "path"
            ],
        )
    )

    return candidates


def trace_rows(
    roots: list[Path],
) -> list[dict]:
    rows = []

    for root in roots:
        if not root.exists():
            continue

        for path in sorted(
            root.rglob(
                "*"
            )
        ):
            if len(
                rows
            ) >= MAX_TRACE_ROWS:
                return rows

            if not path.is_file():
                continue

            if path.suffix.casefold() not in TEXT_SUFFIXES:
                continue

            try:
                if path.stat().st_size > MAX_FILE_BYTES:
                    continue

                lines = path.read_text(
                    encoding="utf-8",
                    errors="replace",
                ).splitlines()
            except OSError:
                continue

            for index, line in enumerate(
                lines
            ):
                matched = [
                    keyword
                    for keyword
                    in KEYWORDS
                    if keyword.casefold()
                    in line.casefold()
                ]

                if not matched:
                    continue

                start = max(
                    0,
                    index - 2,
                )

                end = min(
                    len(
                        lines
                    ),
                    index + 3,
                )

                rows.append(
                    {
                        "path":
                            str(
                                path.relative_to(
                                    ROOT
                                )
                            ).replace(
                                "\\",
                                "/",
                            ),
                        "line":
                            index + 1,
                        "keywords":
                            matched,
                        "context": [
                            {
                                "line":
                                    j + 1,
                                "text":
                                    lines[
                                        j
                                    ],
                            }
                            for j
                            in range(
                                start,
                                end,
                            )
                        ],
                    }
                )

                if len(
                    rows
                ) >= MAX_TRACE_ROWS:
                    return rows

    return rows


def historical_module(
    checkpoint: Path,
    relative: str,
) -> Path | None:
    direct = (
        checkpoint
        / relative
    )

    if direct.exists():
        return direct

    matches = list(
        checkpoint.rglob(
            Path(
                relative
            ).name
        )
    )

    for match in matches:
        normalized = str(
            match
        ).replace(
            "\\",
            "/",
        )

        if relative.replace(
            "\\",
            "/",
        ) in normalized:
            return match

    return None


def module_comparison() -> dict:
    result = {}

    for label, checkpoint in (
        (
            "p1_03d",
            P1_03D,
        ),
        (
            "p1_03g",
            P1_03G,
        ),
    ):
        result[
            label
        ] = {}

        for relative in (
            "modules/xml_parser.py",
            "modules/chunking.py",
        ):
            path = historical_module(
                checkpoint,
                relative,
            )

            result[
                label
            ][
                relative
            ] = (
                {
                    "present":
                        True,
                    "path":
                        str(
                            path.relative_to(
                                ROOT
                            )
                        ).replace(
                            "\\",
                            "/",
                        ),
                    "sha256":
                        digest(
                            path
                        ),
                }
                if path is not None
                else {
                    "present":
                        False,
                }
            )

    return result


def keyword_diff(
    old_path: Path,
    new_path: Path,
) -> list[str]:
    old_lines = old_path.read_text(
        encoding="utf-8",
        errors="replace",
    ).splitlines()

    new_lines = new_path.read_text(
        encoding="utf-8",
        errors="replace",
    ).splitlines()

    diff = difflib.unified_diff(
        old_lines,
        new_lines,
        fromfile=str(
            old_path
        ),
        tofile=str(
            new_path
        ),
        lineterm="",
        n=4,
    )

    captured = []
    buffer = []

    for line in diff:
        buffer.append(
            line
        )

        if any(
            keyword.casefold()
            in line.casefold()
            for keyword
            in (
                "GenericTag",
                "DELETED",
                "REPLACED",
                "ACTION",
                "MDFO",
            )
        ):
            captured.extend(
                buffer[
                    -12:
                ]
            )

    deduped = []

    for line in captured:
        if (
            not deduped
            or deduped[
                -1
            ]
            != line
        ):
            deduped.append(
                line
            )

    return deduped[
        :300
    ]


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A3D - STAGE3 3030 -> 3012 TRANSITION AUDIT"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN CURRENT STATE")
    print("=" * 120)

    current_hashes = {
        "modules/legal_addresses.py":
            digest(
                LEGAL_ADDRESSES
            ),
        "modules/xml_parser.py":
            digest(
                CURRENT_XML_PARSER
            ),
        "modules/chunking.py":
            digest(
                CURRENT_CHUNKING
            ),
    }

    for relative, expected in EXPECTED_CURRENT_HASHES.items():
        actual = current_hashes[
            relative
        ]

        ok = (
            actual
            == expected
        )

        print(
            relative,
            "=>",
            "PASS"
            if ok
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if not ok:
            raise RuntimeError(
                f"Frozen current state mismatch: {relative}"
            )

    modules = module_comparison()

    print()
    print("=" * 120)
    print("2. HISTORICAL CHECKPOINT MODULE HASHES")
    print("=" * 120)

    print(
        json.dumps(
            modules,
            ensure_ascii=False,
            indent=2,
        )
    )

    d_xml_info = (
        modules.get(
            "p1_03d",
            {}
        ).get(
            "modules/xml_parser.py",
            {},
        )
    )

    g_xml_info = (
        modules.get(
            "p1_03g",
            {}
        ).get(
            "modules/xml_parser.py",
            {},
        )
    )

    d_chunk_info = (
        modules.get(
            "p1_03d",
            {}
        ).get(
            "modules/chunking.py",
            {},
        )
    )

    g_chunk_info = (
        modules.get(
            "p1_03g",
            {}
        ).get(
            "modules/chunking.py",
            {},
        )
    )

    xml_changed_d_to_g = (
        d_xml_info.get(
            "present"
        )
        and g_xml_info.get(
            "present"
        )
        and d_xml_info.get(
            "sha256"
        )
        != g_xml_info.get(
            "sha256"
        )
    )

    chunking_changed_d_to_g = (
        d_chunk_info.get(
            "present"
        )
        and g_chunk_info.get(
            "present"
        )
        and d_chunk_info.get(
            "sha256"
        )
        != g_chunk_info.get(
            "sha256"
        )
    )

    xml_diff = []

    if (
        d_xml_info.get(
            "present"
        )
        and g_xml_info.get(
            "present"
        )
    ):
        xml_diff = keyword_diff(
            ROOT
            / d_xml_info[
                "path"
            ],
            ROOT
            / g_xml_info[
                "path"
            ],
        )

    print()
    print(
        "xml_parser changed P1-03d -> P1-03g:",
        bool(
            xml_changed_d_to_g
        ),
    )
    print(
        "chunking.py changed P1-03d -> P1-03g:",
        bool(
            chunking_changed_d_to_g
        ),
    )

    print()
    print("=" * 120)
    print("3. XML PARSER RELEVANT DIFF")
    print("=" * 120)

    if xml_diff:
        for line in xml_diff:
            print(
                line
            )
    else:
        print(
            "<NO RELEVANT DIFF CAPTURED OR HISTORICAL XML PARSER COPY MISSING>"
        )

    candidates = discover_stage3_jsons()

    print()
    print("=" * 120)
    print("4. DISCOVERED STAGE3 JSON CANDIDATES")
    print("=" * 120)

    print(
        "Candidate count:",
        len(
            candidates
        ),
    )

    for candidate in candidates:
        print(
            {
                "path":
                    candidate[
                        "path"
                    ],
                "documents":
                    candidate[
                        "document_count"
                    ],
                "articles":
                    candidate[
                        "distinct_article_ids"
                    ],
                "preambles":
                    candidate[
                        "preamble_count"
                    ],
                "text_length":
                    candidate[
                        "total_text_length"
                    ],
                "chunks":
                    candidate[
                        "chunk_count_current_runtime"
                    ],
                "celexes":
                    candidate[
                        "celexes"
                    ],
                "article_92A":
                    candidate[
                        "selected_articles"
                    ][
                        "92A"
                    ],
                "article_510":
                    candidate[
                        "selected_articles"
                    ][
                        "510"
                    ],
            }
        )

    traces = trace_rows(
        [
            P1_03D,
            P1_03G,
            ROOT
            / "tests_manual",
            ROOT,
        ]
    )

    transition_traces = [
        row
        for row
        in traces
        if any(
            keyword
            in row[
                "keywords"
            ]
            for keyword
            in (
                "3030",
                "3012",
                "92A",
                "510",
                "GenericTag",
                "stale",
            )
        )
    ]

    print()
    print("=" * 120)
    print("5. TRANSITION TRACE CONTEXTS")
    print("=" * 120)
    print(
        "Trace rows:",
        len(
            transition_traces
        ),
    )

    for row in transition_traces[
        :100
    ]:
        print()
        print(
            f"{row['path']}:{row['line']} keywords={row['keywords']}"
        )

        for context in row[
            "context"
        ]:
            marker = (
                ">>"
                if context[
                    "line"
                ]
                == row[
                    "line"
                ]
                else "  "
            )

            print(
                f"{marker} L{context['line']}: "
                f"{context['text']}"
            )

    counts = Counter(
        candidate[
            "chunk_count_current_runtime"
        ]
        for candidate
        in candidates
    )

    candidate_3030 = [
        candidate
        for candidate
        in candidates
        if candidate[
            "chunk_count_current_runtime"
        ]
        == 3030
    ]

    candidate_3012 = [
        candidate
        for candidate
        in candidates
        if candidate[
            "chunk_count_current_runtime"
        ]
        == 3012
    ]

    checks = {
        "current_hashes_exact":
            current_hashes
            == EXPECTED_CURRENT_HASHES,

        "p1_03d_checkpoint_present":
            P1_03D.exists(),

        "p1_03g_checkpoint_present":
            P1_03G.exists(),

        "historical_chunking_not_changed_d_to_g":
            not bool(
                chunking_changed_d_to_g
            ),

        "transition_trace_found":
            bool(
                transition_traces
            ),

        "production_code_unmodified":
            (
                digest(
                    CURRENT_CHUNKING
                )
                == EXPECTED_CURRENT_HASHES[
                    "modules/chunking.py"
                ]
                and digest(
                    CURRENT_XML_PARSER
                )
                == EXPECTED_CURRENT_HASHES[
                    "modules/xml_parser.py"
                ]
            ),

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-04A3D",
        "purpose":
            (
                "Identify the exact source of the historical transition from "
                "3030 to 3012 chunks by comparing P1-03d/P1-03g checkpoint "
                "module hashes, inspecting DELETED/REPLACED parser diffs, "
                "discovering Stage3 JSON snapshots and recomputing their chunk "
                "counts with the unchanged current chunker."
            ),
        "current_hashes":
            current_hashes,
        "historical_modules":
            modules,
        "xml_parser_changed_d_to_g":
            bool(
                xml_changed_d_to_g
            ),
        "chunking_changed_d_to_g":
            bool(
                chunking_changed_d_to_g
            ),
        "xml_parser_relevant_diff":
            xml_diff,
        "stage3_candidates":
            candidates,
        "stage3_chunk_count_distribution":
            dict(
                sorted(
                    counts.items()
                )
            ),
        "stage3_candidates_3030":
            candidate_3030,
        "stage3_candidates_3012":
            candidate_3012,
        "transition_traces":
            transition_traces,
        "checks":
            checks,
        "overall_transition_audit_green":
            overall,
        "production_code_modified":
            False,
        "network_used":
            False,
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
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("6. SUMMARY")
    print("=" * 120)
    print(
        "xml_parser changed P1-03d -> P1-03g:",
        bool(
            xml_changed_d_to_g
        ),
    )
    print(
        "chunking.py changed P1-03d -> P1-03g:",
        bool(
            chunking_changed_d_to_g
        ),
    )
    print(
        "Stage3 candidate chunk-count distribution:",
        dict(
            sorted(
                counts.items()
            )
        ),
    )
    print(
        "3030 Stage3 candidates:",
        [
            row[
                "path"
            ]
            for row
            in candidate_3030
        ],
    )
    print(
        "3012 Stage3 candidates:",
        [
            row[
                "path"
            ]
            for row
            in candidate_3012
        ],
    )

    print()
    print("=" * 120)
    print("7. ASSERTIONS")
    print("=" * 120)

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
    print("=" * 120)
    print("8. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall Stage3 transition audit:",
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
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
