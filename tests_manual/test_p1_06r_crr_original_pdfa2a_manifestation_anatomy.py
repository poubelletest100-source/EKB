from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import inspect
import json
from pathlib import Path
import re
import sys
from typing import Any

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper
from modules.http_client import build_session


PHASE = "P1-06R"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06r"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "crr_original_pdfa2a_manifestation_anatomy.json"
)

Q_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06q_identity_redirect_language_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        "230140af29012f43e4563643b8d62214f42ff3d2660d0a7277ea1a65161c9421",

    "tests_manual/test_p1_06q7_real_find_eli_normal_workflow_identity_anatomy.py":
        "4cf8254e8088f85d6614042f55cb7343acbd412355a370384eacd983689ac843",

    "tests_manual/checkpoint_p1_06q_identity_redirect_language_green.py":
        "226c790d14d69828c248728cb4359f4afd21b775b6985f6ce585b8848e8b1ac5",

    "Q/MANIFEST.json":
        "03bda17dbad2eb9ad3c4d914df939ac496232b999493797305be8bb12098728d",

    "Q/SHA256SUMS.txt":
        "500a762ab54e46bc429530511b65c5d47a938ac1fbecd7880077604bd90a098b",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p2_real_eurlex_manifestation_type_anatomy.py",

    "tests_manual/test_p1_06q7_real_find_eli_normal_workflow_identity_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q7_real_find_eli_normal_workflow_identity_anatomy.py",

    "tests_manual/checkpoint_p1_06q_identity_redirect_language_green.py":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06q_identity_redirect_language_green.py",

    "Q/MANIFEST.json":
        Q_CHECKPOINT / "MANIFEST.json",

    "Q/SHA256SUMS.txt":
        Q_CHECKPOINT / "SHA256SUMS.txt",
}


PROBES = [
    {
        "name": "crr_original",
        "celex": "32013R0575",
        "url":
            "https://eur-lex.europa.eu/legal-content/EN/TXT/XML/?uri=CELEX:32013R0575",
    },
    {
        "name": "crr_consolidated",
        "celex": "02013R0575-20260626",
        "url":
            "https://eur-lex.europa.eu/legal-content/EN/TXT/XML/?uri=CELEX:02013R0575-20260626",
    },
    {
        "name": "dora_original",
        "celex": "32022R2554",
        "url":
            "https://eur-lex.europa.eu/legal-content/EN/TXT/XML/?uri=CELEX:32022R2554",
    },
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def tag_local_name(tag: Any) -> str:
    name = getattr(tag, "name", "") or ""
    return str(name).split(":")[-1].lower()


def attr_ci(tag: Any, *names: str) -> str | None:
    wanted = {name.lower() for name in names}

    for key, value in getattr(tag, "attrs", {}).items():
        if str(key).lower() in wanted:
            if isinstance(value, list):
                return " ".join(str(item) for item in value)
            return str(value)

    return None


def text_ci(tag: Any, names: set[str]) -> str | None:
    for child in tag.find_all(True):
        if tag_local_name(child) in names:
            value = child.get_text(" ", strip=True)
            if value:
                return value
    return None


def first_url_candidate(tag: Any) -> str | None:
    candidates: list[str] = []

    for key, value in getattr(tag, "attrs", {}).items():
        key_lower = str(key).lower()
        if any(
            token in key_lower
            for token in (
                "href",
                "resource",
                "about",
                "url",
            )
        ):
            if isinstance(value, list):
                candidates.extend(str(item) for item in value)
            else:
                candidates.append(str(value))

    for child in tag.find_all(True):
        for key, value in getattr(child, "attrs", {}).items():
            key_lower = str(key).lower()

            if any(
                token in key_lower
                for token in (
                    "href",
                    "resource",
                    "about",
                    "url",
                )
            ):
                if isinstance(value, list):
                    candidates.extend(str(item) for item in value)
                else:
                    candidates.append(str(value))

        text = child.get_text(" ", strip=True)
        if text.startswith(("http://", "https://")):
            candidates.append(text)

    for value in candidates:
        if value.startswith(("http://", "https://")):
            return value

    return None


def manifestation_rows(
    soup: BeautifulSoup,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # The Publications Office/EUR-Lex notice has varied RDF/XML shapes
    # over time. Characterize any element carrying manifestation-type
    # or any descendant manifestation-type field.
    candidates = []

    for tag in soup.find_all(True):
        attr_type = attr_ci(
            tag,
            "manifestation-type",
            "manifestation_type",
        )

        child_type = text_ci(
            tag,
            {
                "manifestation-type",
                "manifestation_type",
            },
        )

        if attr_type or child_type:
            candidates.append(
                (
                    tag,
                    attr_type or child_type,
                )
            )

    seen = set()

    for tag, manifest_type in candidates:
        url = first_url_candidate(tag)

        language = (
            attr_ci(
                tag,
                "language",
                "lang",
                "xml:lang",
            )
            or text_ci(
                tag,
                {
                    "language",
                    "lang",
                },
            )
        )

        mime = (
            attr_ci(
                tag,
                "mime-type",
                "mime_type",
                "format",
            )
            or text_ci(
                tag,
                {
                    "mime-type",
                    "mime_type",
                    "format",
                },
            )
        )

        key = (
            str(manifest_type).strip().lower(),
            language,
            mime,
            url,
        )

        if key in seen:
            continue

        seen.add(key)

        rows.append(
            {
                "manifestation_type":
                    str(manifest_type).strip().lower(),

                "language":
                    language,

                "mime":
                    mime,

                "url":
                    url,

                "tag_name":
                    str(
                        getattr(
                            tag,
                            "name",
                            "",
                        )
                    ),

                "attrs": {
                    str(k):
                        (
                            list(v)
                            if isinstance(v, list)
                            else str(v)
                        )
                    for k, v
                    in getattr(
                        tag,
                        "attrs",
                        {},
                    ).items()
                },
            }
        )

    return rows


def summarize_rows(
    rows: list[dict[str, Any]],
) -> dict[str, Any]:
    type_counts = Counter(
        row[
            "manifestation_type"
        ]
        for row in rows
    )

    by_type_language: dict[str, Counter] = defaultdict(
        Counter
    )

    by_type_mime: dict[str, Counter] = defaultdict(
        Counter
    )

    url_presence: dict[str, Counter] = defaultdict(
        Counter
    )

    for row in rows:
        manifest_type = row[
            "manifestation_type"
        ]

        by_type_language[
            manifest_type
        ][
            row.get(
                "language"
            )
            or "<NONE>"
        ] += 1

        by_type_mime[
            manifest_type
        ][
            row.get(
                "mime"
            )
            or "<NONE>"
        ] += 1

        url_presence[
            manifest_type
        ][
            "url"
            if row.get(
                "url"
            )
            else "no_url"
        ] += 1

    return {
        "type_counts":
            dict(
                sorted(
                    type_counts.items()
                )
            ),

        "by_type_language": {
            key:
                dict(
                    sorted(
                        counter.items()
                    )
                )
            for key, counter
            in sorted(
                by_type_language.items()
            )
        },

        "by_type_mime": {
            key:
                dict(
                    sorted(
                        counter.items()
                    )
                )
            for key, counter
            in sorted(
                by_type_mime.items()
            )
        },

        "url_presence": {
            key:
                dict(
                    sorted(
                        counter.items()
                    )
                )
            for key, counter
            in sorted(
                url_presence.items()
            )
        },

        "pdfa1a_sample":
            [
                row
                for row in rows
                if row[
                    "manifestation_type"
                ]
                == "pdfa1a"
            ][
                :5
            ],

        "pdfa2a_sample":
            [
                row
                for row in rows
                if row[
                    "manifestation_type"
                ]
                == "pdfa2a"
            ][
                :10
            ],
    }


def runtime_parse(
    soup: BeautifulSoup,
) -> dict[str, Any]:
    try:
        parsed = eli_scraper._parse_manifestations(
            soup
        )
        exception = None
    except Exception as exc:
        parsed = {}
        exception = {
            "type":
                type(exc).__name__,
            "message":
                str(exc),
        }

    normalized: dict[str, list[str]] = {}

    for key, urls in parsed.items():
        normalized[
            repr(
                key
            )
        ] = list(
            urls
        )

    type_counts = Counter()

    for key, urls in parsed.items():
        try:
            _format_name, manifestation_type = key
        except Exception:
            manifestation_type = repr(
                key
            )

        type_counts[
            str(
                manifestation_type
            )
        ] += len(
            urls
        )

    return {
        "parsed":
            normalized,

        "type_url_counts":
            dict(
                sorted(
                    type_counts.items()
                )
            ),

        "exception":
            exception,
    }


def source_analysis() -> dict[str, Any]:
    source = inspect.getsource(
        eli_scraper._parse_manifestations
    )

    mapping_source = inspect.getsource(
        eli_scraper
    )

    lines = []

    patterns = [
        "manifestation-type",
        "pdfa1a",
        "pdfa2a",
        "fmx4",
        "xhtml",
        "language",
        "lang",
        "ENG",
        "EN",
        "resource",
        "href",
    ]

    for lineno, line in enumerate(
        source.splitlines(),
        start=1,
    ):
        matched = [
            pattern
            for pattern in patterns
            if pattern.lower()
            in line.lower()
        ]

        if matched:
            lines.append(
                {
                    "lineno":
                        lineno,
                    "line":
                        line,
                    "matched":
                        matched,
                }
            )

    manifest_map_matches = []

    for match in re.finditer(
        r"(?i)(pdfa1a|pdfa2a|fmx4|xhtml5?|print)",
        mapping_source,
    ):
        start = mapping_source.rfind(
            "\n",
            0,
            match.start(),
        ) + 1

        end = mapping_source.find(
            "\n",
            match.end(),
        )

        if end < 0:
            end = len(
                mapping_source
            )

        snippet = mapping_source[
            start:end
        ]

        if snippet not in manifest_map_matches:
            manifest_map_matches.append(
                snippet
            )

    return {
        "parse_source":
            source,

        "interesting_lines":
            lines,

        "module_manifestation_mapping_lines":
            manifest_map_matches,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06R - CRR ORIGINAL pdfa2a MANIFESTATION ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[
            name
        ]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )
        initial_hashes[
            name
        ] = actual

        print(
            name,
            "=>",
            "PASS"
            if actual == expected
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if actual != expected:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. _parse_manifestations SOURCE")
    print("=" * 120)

    source = source_analysis()

    print(
        source[
            "parse_source"
        ]
    )

    print()
    print(
        "MAPPING LINES:"
    )
    print(
        json.dumps(
            source[
                "module_manifestation_mapping_lines"
            ],
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("3. REAL EUR-LEX NOTICE PROBES")
    print("=" * 120)

    session = build_session()
    results = []

    try:
        for probe in PROBES:
            print()
            print(
                "---",
                probe[
                    "name"
                ],
                probe[
                    "celex"
                ],
                "---",
            )

            try:
                response = session.get(
                    probe[
                        "url"
                    ],
                    timeout=(20, 180),
                    headers={
                        "Accept":
                            "application/xml,text/xml,*/*;q=0.8",
                    },
                )

                response.raise_for_status()

                soup = BeautifulSoup(
                    response.content,
                    "xml",
                )

                independent_rows = manifestation_rows(
                    soup
                )

                independent_summary = summarize_rows(
                    independent_rows
                )

                runtime = runtime_parse(
                    soup
                )

                row = {
                    **probe,

                    "http_ok":
                        True,

                    "status_code":
                        response.status_code,

                    "final_url":
                        response.url,

                    "content_type":
                        response.headers.get(
                            "Content-Type"
                        ),

                    "response_bytes":
                        len(
                            response.content
                        ),

                    "independent":
                        independent_summary,

                    "runtime":
                        runtime,

                    "exception":
                        None,
                }

            except Exception as exc:
                row = {
                    **probe,

                    "http_ok":
                        False,

                    "status_code":
                        getattr(
                            getattr(
                                exc,
                                "response",
                                None,
                            ),
                            "status_code",
                            None,
                        ),

                    "final_url":
                        None,

                    "content_type":
                        None,

                    "response_bytes":
                        None,

                    "independent":
                        None,

                    "runtime":
                        None,

                    "exception": {
                        "type":
                            type(exc).__name__,
                        "message":
                            str(exc),
                    },
                }

            results.append(
                row
            )

            print(
                json.dumps(
                    row,
                    ensure_ascii=False,
                    indent=2,
                )
            )

    finally:
        session.close()

    successful = [
        row
        for row in results
        if row[
            "http_ok"
        ]
    ]

    by_name = {
        row[
            "name"
        ]:
            row
        for row in results
    }

    def independent_count(
        name: str,
        manifest_type: str,
    ) -> int:
        row = by_name[
            name
        ]

        return int(
            (
                row.get(
                    "independent"
                )
                or {}
            )
            .get(
                "type_counts",
                {},
            )
            .get(
                manifest_type,
                0,
            )
        )

    def runtime_count(
        name: str,
        manifest_type: str,
    ) -> int:
        row = by_name[
            name
        ]

        return int(
            (
                row.get(
                    "runtime"
                )
                or {}
            )
            .get(
                "type_url_counts",
                {},
            )
            .get(
                manifest_type,
                0,
            )
        )

    comparison = {
        name: {
            "pdfa1a_independent":
                independent_count(
                    name,
                    "pdfa1a",
                ),

            "pdfa1a_runtime":
                runtime_count(
                    name,
                    "pdfa1a",
                ),

            "pdfa2a_independent":
                independent_count(
                    name,
                    "pdfa2a",
                ),

            "pdfa2a_runtime":
                runtime_count(
                    name,
                    "pdfa2a",
                ),

            "fmx4_independent":
                independent_count(
                    name,
                    "fmx4",
                ),

            "fmx4_runtime":
                runtime_count(
                    name,
                    "fmx4",
                ),

            "xhtml_independent":
                independent_count(
                    name,
                    "xhtml",
                ),

            "xhtml_runtime":
                runtime_count(
                    name,
                    "xhtml",
                ),
        }
        for name
        in by_name
    }

    print()
    print("=" * 120)
    print("4. CROSS-PROBE COMPARISON")
    print("=" * 120)

    print(
        json.dumps(
            comparison,
            ensure_ascii=False,
            indent=2,
        )
    )

    final_hashes = {
        name:
            digest(
                path
            )
        for name, path
        in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "all_three_real_probes_http_ok":
            len(
                successful
            )
            == len(
                PROBES
            ),

        "crr_original_has_independent_pdfa2a":
            independent_count(
                "crr_original",
                "pdfa2a",
            )
            > 0,

        "crr_consolidated_has_independent_pdfa2a":
            independent_count(
                "crr_consolidated",
                "pdfa2a",
            )
            > 0,

        "dora_original_has_independent_pdfa2a":
            independent_count(
                "dora_original",
                "pdfa2a",
            )
            > 0,

        "runtime_parser_completed_all_three":
            all(
                row.get(
                    "runtime",
                    {},
                ).get(
                    "exception"
                )
                is None
                for row in successful
            ),

        "frozen_hashes_unchanged":
            final_hashes
            == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_used":
            True,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            PHASE,

        "purpose":
            (
                "Characterize the previously observed CRR-original pdfa2a "
                "manifestation discrepancy. Compare independent XML anatomy "
                "with eli_scraper._parse_manifestations for CRR original, "
                "CRR consolidated and DORA original. No product contract or "
                "RED is defined in this phase."
            ),

        "source_analysis":
            source,

        "probes":
            results,

        "comparison":
            comparison,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "contract_defined":
            False,

        "production_code_modified":
            False,

        "network_used":
            True,

        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                initial_hashes,
            "final":
                final_hashes,
        },
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("5. ASSERTIONS")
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
    print("6. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06R CRR pdfa2a anatomy:",
        (
            "GREEN"
            if not failing
            else "RED"
        ),
    )

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Contract defined:",
        False,
    )

    print(
        "Production code modified:",
        False,
    )

    print(
        "Network used:",
        True,
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
