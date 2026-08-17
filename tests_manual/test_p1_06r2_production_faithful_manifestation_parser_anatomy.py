from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import inspect
import json
from pathlib import Path
import re
import sys
from typing import Any
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper
from modules.http_client import build_session


PHASE = "P1-06R2"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06r2"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "production_faithful_manifestation_parser_anatomy.json"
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

    "tests_manual/test_p1_06r_crr_original_pdfa2a_manifestation_anatomy.py":
        "67b3b27d0aa6ac094df411fe7f50b2827e9c582280844490a2a89b5c798584e0",

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        "230140af29012f43e4563643b8d62214f42ff3d2660d0a7277ea1a65161c9421",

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

    "tests_manual/test_p1_06r_crr_original_pdfa2a_manifestation_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06r_crr_original_pdfa2a_manifestation_anatomy.py",

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p2_real_eurlex_manifestation_type_anatomy.py",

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

SUPPORTED = {
    "fmx4": "xml",
    "pdfa1a": "pdf",
    "pdfa2a": "pdf",
    "xhtml": "html",
}

LANG_RE = re.compile(
    r"\.([A-Z]{3})\.(?:fmx4|pdfa1a|pdfa2a|xhtml)$",
    re.IGNORECASE,
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def local_name(tag: str) -> str:
    return tag.split("}", 1)[-1].upper()


def exact_manifestation_elements(
    content: bytes,
) -> list[ET.Element]:
    root = ET.fromstring(content)

    return [
        element
        for element in root.iter()
        if local_name(element.tag)
        == "MANIFESTATION"
    ]


def child_elements_by_local_name(
    element: ET.Element,
    name: str,
) -> list[ET.Element]:
    wanted = name.upper()

    return [
        child
        for child in element.iter()
        if local_name(child.tag)
        == wanted
    ]


def exact_item_urls(
    manifestation: ET.Element,
) -> list[str]:
    urls = []

    for item in child_elements_by_local_name(
        manifestation,
        "MANIFESTATION_HAS_ITEM",
    ):
        for sameas in child_elements_by_local_name(
            item,
            "SAMEAS",
        ):
            for value in child_elements_by_local_name(
                sameas,
                "VALUE",
            ):
                text = (
                    value.text
                    or ""
                ).strip()

                if text:
                    urls.append(
                        text
                    )

    return urls


def language_from_url(
    url: str,
) -> str | None:
    match = LANG_RE.search(
        url
    )

    if match is None:
        return None

    return match.group(1).upper()


def exact_oracle(
    content: bytes,
) -> dict[str, Any]:
    manifestations = exact_manifestation_elements(
        content
    )

    by_type: dict[
        str,
        list[dict[str, Any]],
    ] = defaultdict(list)

    for index, element in enumerate(
        manifestations
    ):
        manifest_type = (
            element.attrib.get(
                "manifestation-type"
            )
            or element.attrib.get(
                "MANIFESTATION-TYPE"
            )
        )

        if not manifest_type:
            continue

        manifest_type = str(
            manifest_type
        ).strip().lower()

        urls = exact_item_urls(
            element
        )

        by_type[
            manifest_type
        ].append(
            {
                "index":
                    index,

                "urls":
                    urls,

                "url_count":
                    len(
                        urls
                    ),

                "languages_from_urls":
                    sorted(
                        {
                            language
                            for url in urls
                            if (
                                language :=
                                language_from_url(
                                    url
                                )
                            )
                        }
                    ),

                "attrs": {
                    str(key):
                        str(value)
                    for key, value
                    in element.attrib.items()
                },

                "child_local_names":
                    [
                        local_name(
                            child.tag
                        )
                        for child
                        in list(
                            element
                        )
                    ],
            }
        )

    summary = {}

    for manifest_type, rows in sorted(
        by_type.items()
    ):
        all_urls = [
            url
            for row in rows
            for url in row[
                "urls"
            ]
        ]

        summary[
            manifest_type
        ] = {
            "manifestation_count":
                len(
                    rows
                ),

            "manifestations_with_item_urls":
                sum(
                    row[
                        "url_count"
                    ]
                    > 0
                    for row in rows
                ),

            "manifestations_without_item_urls":
                sum(
                    row[
                        "url_count"
                    ]
                    == 0
                    for row in rows
                ),

            "total_item_urls":
                len(
                    all_urls
                ),

            "unique_item_urls":
                len(
                    set(
                        all_urls
                    )
                ),

            "languages_from_urls":
                dict(
                    sorted(
                        Counter(
                            language
                            for url in all_urls
                            if (
                                language :=
                                language_from_url(
                                    url
                                )
                            )
                        ).items()
                    )
                ),

            "first_manifestations":
                rows[:3],

            "last_manifestations":
                rows[-3:],

            "first_urls":
                all_urls[:5],

            "last_urls":
                all_urls[-5:],
        }

    return {
        "total_manifestation_elements":
            len(
                manifestations
            ),

        "type_summary":
            summary,
    }


def normalize_runtime(
    parsed: dict,
) -> dict[str, Any]:
    rows = {}

    for key, urls in parsed.items():
        format_name, manifest_type = key

        rows[
            manifest_type
        ] = {
            "format":
                format_name,

            "url_count":
                len(
                    urls
                ),

            "unique_url_count":
                len(
                    set(
                        urls
                    )
                ),

            "languages_from_urls":
                dict(
                    sorted(
                        Counter(
                            language
                            for url in urls
                            if (
                                language :=
                                language_from_url(
                                    url
                                )
                            )
                        ).items()
                    )
                ),

            "first_urls":
                list(
                    urls[:5]
                ),

            "last_urls":
                list(
                    urls[-5:]
                ),
        }

    return rows


def parse_with_soup_mode(
    content: bytes,
    mode: str,
) -> dict[str, Any]:
    soup = BeautifulSoup(
        content,
        mode,
    )

    notice_lower = soup.find(
        "notice"
    )
    notice_upper = soup.find(
        "NOTICE"
    )

    manifestation_lower_count = len(
        soup.find_all(
            "manifestation"
        )
    )

    manifestation_upper_count = len(
        soup.find_all(
            "MANIFESTATION"
        )
    )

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

    return {
        "mode":
            mode,

        "notice_lower_found":
            notice_lower
            is not None,

        "notice_upper_found":
            notice_upper
            is not None,

        "manifestation_lower_count":
            manifestation_lower_count,

        "manifestation_upper_count":
            manifestation_upper_count,

        "runtime":
            normalize_runtime(
                parsed
            ),

        "runtime_exception":
            exception,
    }


def compare_type(
    oracle: dict[str, Any],
    runtime: dict[str, Any],
    manifest_type: str,
) -> dict[str, Any]:
    oracle_type = (
        oracle[
            "type_summary"
        ].get(
            manifest_type,
            {},
        )
    )

    runtime_type = (
        runtime.get(
            manifest_type,
            {}
        )
    )

    oracle_urls = set()

    for row in (
        oracle_type.get(
            "first_manifestations",
            []
        )
        + oracle_type.get(
            "last_manifestations",
            []
        )
    ):
        oracle_urls.update(
            row.get(
                "urls",
                []
            )
        )

    return {
        "oracle_manifestation_count":
            oracle_type.get(
                "manifestation_count",
                0,
            ),

        "oracle_manifestations_with_item_urls":
            oracle_type.get(
                "manifestations_with_item_urls",
                0,
            ),

        "oracle_total_item_urls":
            oracle_type.get(
                "total_item_urls",
                0,
            ),

        "oracle_unique_item_urls":
            oracle_type.get(
                "unique_item_urls",
                0,
            ),

        "runtime_url_count":
            runtime_type.get(
                "url_count",
                0,
            ),

        "runtime_unique_url_count":
            runtime_type.get(
                "unique_url_count",
                0,
            ),

        "runtime_present":
            manifest_type
            in runtime,

        "oracle_languages_from_urls":
            oracle_type.get(
                "languages_from_urls",
                {},
            ),

        "runtime_languages_from_urls":
            runtime_type.get(
                "languages_from_urls",
                {},
            ),
    }


def source_evidence() -> dict[str, Any]:
    scrape_source = inspect.getsource(
        eli_scraper.scrape_eli_content
    )

    parse_source = inspect.getsource(
        eli_scraper._parse_manifestations
    )

    return {
        "scrape_uses_lxml_html_parser":
            (
                'BeautifulSoup(notice_response.content, "lxml")'
                in scrape_source
            ),

        "parse_source":
            parse_source,

        "assignment_overwrites_same_type_key":
            (
                "content_urls[key] = urls"
                in parse_source
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06R2 - PRODUCTION-FAITHFUL MANIFESTATION PARSER ANATOMY"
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
    print("2. SOURCE EVIDENCE")
    print("=" * 120)

    source = source_evidence()

    print(
        json.dumps(
            source,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("3. REAL EUR-LEX PROBES")
    print("=" * 120)

    session = build_session()
    rows = []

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

            oracle = exact_oracle(
                response.content
            )

            production = parse_with_soup_mode(
                response.content,
                "lxml",
            )

            xml_control = parse_with_soup_mode(
                response.content,
                "xml",
            )

            comparison = {
                manifest_type:
                    compare_type(
                        oracle,
                        production[
                            "runtime"
                        ],
                        manifest_type,
                    )
                for manifest_type
                in SUPPORTED
            }

            row = {
                **probe,

                "http_ok":
                    True,

                "status_code":
                    response.status_code,

                "content_type":
                    response.headers.get(
                        "Content-Type"
                    ),

                "response_bytes":
                    len(
                        response.content
                    ),

                "oracle_exact":
                    oracle,

                "production_lxml":
                    production,

                "xml_control":
                    xml_control,

                "comparison":
                    comparison,
            }

            rows.append(
                row
            )

            compact = {
                "name":
                    row[
                        "name"
                    ],

                "response_bytes":
                    row[
                        "response_bytes"
                    ],

                "total_manifestation_elements":
                    oracle[
                        "total_manifestation_elements"
                    ],

                "oracle_type_counts": {
                    key:
                        value[
                            "manifestation_count"
                        ]
                    for key, value
                    in oracle[
                        "type_summary"
                    ].items()
                },

                "oracle_types_with_item_urls": {
                    key:
                        value[
                            "manifestations_with_item_urls"
                        ]
                    for key, value
                    in oracle[
                        "type_summary"
                    ].items()
                },

                "oracle_total_item_urls": {
                    key:
                        value[
                            "total_item_urls"
                        ]
                    for key, value
                    in oracle[
                        "type_summary"
                    ].items()
                },

                "production_runtime": {
                    key:
                        value[
                            "url_count"
                        ]
                    for key, value
                    in production[
                        "runtime"
                    ].items()
                },

                "production_notice_lower_found":
                    production[
                        "notice_lower_found"
                    ],

                "production_manifestation_lower_count":
                    production[
                        "manifestation_lower_count"
                    ],

                "xml_control_notice_lower_found":
                    xml_control[
                        "notice_lower_found"
                    ],

                "xml_control_manifestation_upper_count":
                    xml_control[
                        "manifestation_upper_count"
                    ],

                "comparison":
                    comparison,
            }

            print(
                json.dumps(
                    compact,
                    ensure_ascii=False,
                    indent=2,
                )
            )

    finally:
        session.close()

    by_name = {
        row[
            "name"
        ]:
            row
        for row in rows
    }

    print()
    print("=" * 120)
    print("4. CRR ORIGINAL pdfa2a EXACT DETAILS")
    print("=" * 120)

    crr_pdfa2a = (
        by_name[
            "crr_original"
        ][
            "oracle_exact"
        ][
            "type_summary"
        ].get(
            "pdfa2a",
            {},
        )
    )

    print(
        json.dumps(
            crr_pdfa2a,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("5. CROSS-PROBE COMPARISON")
    print("=" * 120)

    cross = {
        row[
            "name"
        ]:
            row[
                "comparison"
            ]
        for row in rows
    }

    print(
        json.dumps(
            cross,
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

        "source_confirms_production_lxml_parser":
            source[
                "scrape_uses_lxml_html_parser"
            ]
            is True,

        "all_three_http_ok":
            len(
                rows
            )
            == len(
                PROBES
            ),

        "all_production_lxml_runtime_completed":
            all(
                row[
                    "production_lxml"
                ][
                    "runtime_exception"
                ]
                is None
                for row in rows
            ),

        "all_production_lxml_found_lowercase_notice":
            all(
                row[
                    "production_lxml"
                ][
                    "notice_lower_found"
                ]
                for row in rows
            ),

        "xml_control_explains_R_zero":
            all(
                not row[
                    "xml_control"
                ][
                    "notice_lower_found"
                ]
                for row in rows
            ),

        "crr_original_exact_pdfa2a_present":
            (
                crr_pdfa2a.get(
                    "manifestation_count",
                    0,
                )
                > 0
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
                "Correct the R harness-only parser-mode defect and characterize "
                "the real manifestation structure using the production-faithful "
                "BeautifulSoup(..., 'lxml') path plus an exact ElementTree oracle "
                "over MANIFESTATION elements and their MANIFESTATION_HAS_ITEM / "
                "SAMEAS / VALUE URLs. No product contract or RED is defined."
            ),

        "r_harness_diagnosis": {
            "classification":
                "HARNESS DEFECT ONLY - NO PRODUCT RED",

            "defect_1":
                (
                    "R passed BeautifulSoup(content, 'xml') to "
                    "_parse_manifestations even though production passes "
                    "BeautifulSoup(content, 'lxml'). XML mode preserved uppercase "
                    "NOTICE/MANIFESTATION names while the product parser searches "
                    "lowercase names."
                ),

            "defect_2":
                (
                    "R independent extraction treated ancestors carrying descendant "
                    "manifestation-type content as candidates and deduplicated them; "
                    "it was not an exact MANIFESTATION-element oracle."
                ),

            "production_code_changed":
                False,
        },

        "source_evidence":
            source,

        "probes":
            rows,

        "cross_probe_comparison":
            cross,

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
    print("6. ASSERTIONS")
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
    print("7. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06R2 production-faithful manifestation anatomy:",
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

    return (
        0
        if not failing
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
