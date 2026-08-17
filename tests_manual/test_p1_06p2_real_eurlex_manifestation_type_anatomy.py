from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import eli_scraper
from modules.http_client import build_session


PHASE = "P1-06P2"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06p2"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "real_eurlex_manifestation_type_anatomy.json"
)

O6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06o6_validated_local_download_cache_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "528cb2f3f0060f1aac9e7135cc62bebcc548da2617e0b6887b99fa9b6e4df32e",

    "tests_manual/test_p1_06p_manifestation_format_coverage_source_anatomy.py":
        "ed45bf4670e8171f964d4a22dd670a638e805fc79b842475f0c9d93377278b2b",

    "O6/MANIFEST.json":
        "e92240d8898af7653bd1581f7ebc7c563997238649db5cc038a7afd647b6425c",

    "O6/SHA256SUMS.txt":
        "0a608813a75a127f033af029d05ce1ba9b7cd4ac70d523a55724ab355077fe65",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06p_manifestation_format_coverage_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p_manifestation_format_coverage_source_anatomy.py",

    "O6/MANIFEST.json":
        O6_CHECKPOINT / "MANIFEST.json",

    "O6/SHA256SUMS.txt":
        O6_CHECKPOINT / "SHA256SUMS.txt",
}


PROBES = [
    {
        "name": "CRR original",
        "celex": "32013R0575",
    },
    {
        "name": "CRR consolidated 2026-06-26",
        "celex": "02013R0575-20260626",
    },
    {
        "name": "DORA original",
        "celex": "32022R2554",
    },
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def local_name(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[-1]
    return tag


def independent_xml_manifestations(
    content: bytes,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "xml_parse_ok": False,
        "xml_parse_error": None,
        "notice_count": 0,
        "manifestation_count": 0,
        "types": [],
        "counts_by_type": {},
        "urls_by_type": {},
    }

    try:
        root = ET.fromstring(content)
    except Exception as exc:
        result["xml_parse_error"] = {
            "type": type(exc).__name__,
            "message": str(exc),
        }
        return result

    result["xml_parse_ok"] = True

    notice_nodes = [
        node
        for node in root.iter()
        if local_name(node.tag).lower() == "notice"
    ]
    result["notice_count"] = len(notice_nodes)

    manifestations = [
        node
        for node in root.iter()
        if local_name(node.tag).lower() == "manifestation"
    ]

    result["manifestation_count"] = len(manifestations)

    counts: Counter[str] = Counter()
    urls: dict[str, list[str]] = defaultdict(list)

    for manifestation in manifestations:
        manifest_type = (
            manifestation.attrib.get("manifestation-type")
            or manifestation.attrib.get("MANIFESTATION-TYPE")
            or ""
        ).strip()

        if not manifest_type:
            manifest_type = "<MISSING>"

        counts[manifest_type] += 1

        for node in manifestation.iter():
            if local_name(node.tag).lower() != "value":
                continue

            value = (node.text or "").strip()

            if (
                value.startswith("http://")
                or value.startswith("https://")
            ):
                urls[manifest_type].append(value)

    result["types"] = sorted(counts)
    result["counts_by_type"] = dict(
        sorted(counts.items())
    )
    result["urls_by_type"] = {
        key: values[:10]
        for key, values in sorted(urls.items())
    }

    return result


def runtime_parser_anatomy(
    content: bytes,
) -> dict[str, Any]:
    soup = BeautifulSoup(
        content,
        "lxml",
    )

    notice_tag = soup.find("notice")
    raw_types = []

    if notice_tag is not None:
        for tag in notice_tag.find_all("manifestation"):
            raw_types.append(
                str(
                    tag.get("manifestation-type")
                    or ""
                ).strip()
                or "<MISSING>"
            )

    parsed = eli_scraper._parse_manifestations(
        soup
    )

    accepted_keys = [
        {
            "folder": folder,
            "manifest_type": manifest_type,
            "url_count": len(urls),
            "sample_urls": urls[:10],
        }
        for (folder, manifest_type), urls
        in sorted(parsed.items())
    ]

    accepted_types = sorted({
        manifest_type
        for (_, manifest_type)
        in parsed.keys()
    })

    raw_type_set = sorted(set(raw_types))

    ignored_types = sorted(
        set(raw_type_set)
        - set(accepted_types)
    )

    return {
        "notice_found":
            notice_tag is not None,
        "raw_manifestation_count":
            len(raw_types),
        "raw_types":
            raw_type_set,
        "raw_counts_by_type":
            dict(sorted(Counter(raw_types).items())),
        "parser_accepted_types":
            accepted_types,
        "parser_accepted_entries":
            accepted_keys,
        "parser_ignored_types":
            ignored_types,
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06P2 - REAL EUR-LEX MANIFESTATION-TYPE ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        initial_hashes[name] = actual

        print(
            name,
            "=>",
            "PASS" if actual == expected else "FAIL",
        )
        print("  SHA256:", actual)

        if actual != expected:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. REAL EUR-LEX PROBES")
    print("=" * 120)

    session = build_session()
    probe_results = []

    try:
        for probe in PROBES:
            celex = probe["celex"]
            url = (
                f"{eli_scraper.config.EURLEX_BASE_URL}"
                f"/legal-content/EN/TXT/XML/"
                f"?uri=CELEX:{celex}"
            )

            print()
            print("-" * 120)
            print(
                probe["name"],
                celex,
            )
            print("Request URL:", url)

            row: dict[str, Any] = {
                "name": probe["name"],
                "celex": celex,
                "request_url": url,
                "status_code": None,
                "final_url": None,
                "content_type": None,
                "content_length_header": None,
                "response_bytes": None,
                "http_ok": False,
                "runtime": None,
                "independent_xml": None,
                "exception": None,
            }

            try:
                response = session.get(
                    url,
                    timeout=eli_scraper.config.REQUEST_TIMEOUT,
                    headers={
                        "Accept":
                            "application/xml,text/xml,*/*;q=0.8"
                    },
                )

                row["status_code"] = response.status_code
                row["final_url"] = response.url
                row["content_type"] = response.headers.get(
                    "Content-Type"
                )
                row["content_length_header"] = (
                    response.headers.get("Content-Length")
                )
                row["response_bytes"] = len(response.content)

                response.raise_for_status()
                row["http_ok"] = True

                row["runtime"] = runtime_parser_anatomy(
                    response.content
                )

                row["independent_xml"] = (
                    independent_xml_manifestations(
                        response.content
                    )
                )

            except Exception as exc:
                row["exception"] = {
                    "type": type(exc).__name__,
                    "message": str(exc),
                }

            probe_results.append(row)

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
        for row in probe_results
        if row["http_ok"]
    ]

    union_runtime_raw_types = sorted({
        manifest_type
        for row in successful
        for manifest_type
        in (
            row["runtime"]["raw_types"]
            if row["runtime"] is not None
            else []
        )
    })

    union_runtime_accepted_types = sorted({
        manifest_type
        for row in successful
        for manifest_type
        in (
            row["runtime"]["parser_accepted_types"]
            if row["runtime"] is not None
            else []
        )
    })

    union_runtime_ignored_types = sorted({
        manifest_type
        for row in successful
        for manifest_type
        in (
            row["runtime"]["parser_ignored_types"]
            if row["runtime"] is not None
            else []
        )
    })

    union_independent_types = sorted({
        manifest_type
        for row in successful
        for manifest_type
        in (
            row["independent_xml"]["types"]
            if row["independent_xml"] is not None
            else []
        )
    })

    rdf_like = sorted({
        manifest_type
        for manifest_type
        in (
            set(union_runtime_raw_types)
            | set(union_independent_types)
        )
        if any(
            token in manifest_type.lower()
            for token in (
                "rdf",
                "ttl",
                "turtle",
                "jsonld",
                "json-ld",
                "ld+json",
            )
        )
    })

    fmx_like = sorted({
        manifest_type
        for manifest_type
        in (
            set(union_runtime_raw_types)
            | set(union_independent_types)
        )
        if any(
            token in manifest_type.lower()
            for token in (
                "fmx",
                "formex",
            )
        )
    })

    observations = {
        "successful_probe_count":
            len(successful),

        "all_successful_runtime_notice_found":
            (
                bool(successful)
                and all(
                    row["runtime"] is not None
                    and row["runtime"]["notice_found"]
                    for row in successful
                )
            ),

        "union_runtime_raw_types":
            union_runtime_raw_types,

        "union_runtime_accepted_types":
            union_runtime_accepted_types,

        "union_runtime_ignored_types":
            union_runtime_ignored_types,

        "union_independent_types":
            union_independent_types,

        "rdf_like_manifestation_types_seen":
            rdf_like,

        "fmx_like_manifestation_types_seen":
            fmx_like,

        "runtime_and_independent_type_sets_match":
            (
                set(union_runtime_raw_types)
                == set(union_independent_types)
            ),
    }

    print()
    print("=" * 120)
    print("3. CROSS-PROBE OBSERVATIONS")
    print("=" * 120)

    print(
        json.dumps(
            observations,
            ensure_ascii=False,
            indent=2,
        )
    )

    final_hashes = {
        name: digest(path)
        for name, path in HASH_PATHS.items()
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes == EXPECTED_HASHES,

        "at_least_one_real_probe_http_ok":
            len(successful) >= 1,

        "at_least_one_runtime_notice_found":
            any(
                row["runtime"] is not None
                and row["runtime"]["notice_found"]
                for row in successful
            ),

        "at_least_one_manifestation_type_observed":
            bool(
                union_runtime_raw_types
                or union_independent_types
            ),

        "frozen_hashes_unchanged":
            final_hashes == EXPECTED_HASHES,

        "production_code_unmodified":
            True,

        "network_used":
            True,
    }

    failing = [
        name
        for name, passed in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase": PHASE,

        "purpose": (
            "Real EUR-Lex read-only anatomy of manifestation-type values "
            "for representative original and consolidated acts. Compare the "
            "runtime BeautifulSoup parser with an independent ElementTree "
            "inventory before defining any RDF or format-coverage contract."
        ),

        "probes":
            probe_results,

        "observations":
            observations,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                initial_hashes,
            "final":
                final_hashes,
        },

        "production_code_modified":
            False,

        "network_used":
            True,

        "contract_defined":
            False,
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
    print("4. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + ("PASS" if passed else "FAIL")
        )

    print()
    print("=" * 120)
    print("5. RESULT")
    print("=" * 120)
    print("Failing checks:", failing)
    print(
        "Overall P1-06P2 real manifestation anatomy:",
        "GREEN" if not failing else "RED",
    )
    print("Summary JSON:", SUMMARY_JSON)
    print("Contract defined:", False)
    print("Production code modified:", False)
    print("Network used:", True)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
