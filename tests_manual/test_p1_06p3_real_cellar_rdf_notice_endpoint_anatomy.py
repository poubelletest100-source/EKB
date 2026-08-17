from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any
from urllib.parse import quote
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.http_client import build_session


PHASE = "P1-06P3"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06p3"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "real_cellar_rdf_notice_endpoint_anatomy.json"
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

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        "230140af29012f43e4563643b8d62214f42ff3d2660d0a7277ea1a65161c9421",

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

    "tests_manual/test_p1_06p2_real_eurlex_manifestation_type_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p2_real_eurlex_manifestation_type_anatomy.py",

    "O6/MANIFEST.json":
        O6_CHECKPOINT / "MANIFEST.json",

    "O6/SHA256SUMS.txt":
        O6_CHECKPOINT / "SHA256SUMS.txt",
}


PROBES = [
    {
        "name": "CRR original via CELEX",
        "ps_name": "celex",
        "ps_id": "32013R0575",
    },
    {
        "name": "DORA original via CELEX",
        "ps_name": "celex",
        "ps_id": "32022R2554",
    },
    {
        "name": "CRR consolidated via CELEX",
        "ps_name": "celex",
        "ps_id": "02013R0575-20260626",
    },
    {
        "name": "CRR consolidated via consolidation",
        "ps_name": "consolidation",
        "ps_id": "2013R0575/20260626",
    },
]

ACCEPT_VARIANTS = [
    "application/rdf+xml",
    "application/rdf+xml;notice=non-inferred",
    "application/rdf+xml;notice=tree",
    "application/rdf+xml;notice=non-inferred-tree",
]


RDF_NS = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def xml_rdf_anatomy(content: bytes) -> dict[str, Any]:
    result: dict[str, Any] = {
        "xml_parse_ok": False,
        "xml_parse_error": None,
        "root_tag": None,
        "root_is_rdf_rdf": False,
        "description_count": 0,
        "subject_like_count": 0,
        "unique_element_local_names_sample": [],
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
    result["root_tag"] = root.tag
    result["root_is_rdf_rdf"] = (
        root.tag == f"{{{RDF_NS}}}RDF"
    )

    descriptions = 0
    subjects = 0
    local_names = set()

    for node in root.iter():
        local = (
            node.tag.rsplit("}", 1)[-1]
            if "}" in node.tag
            else node.tag
        )
        local_names.add(local)

        if node.tag == f"{{{RDF_NS}}}Description":
            descriptions += 1

        if (
            f"{{{RDF_NS}}}about" in node.attrib
            or f"{{{RDF_NS}}}nodeID" in node.attrib
        ):
            subjects += 1

    result["description_count"] = descriptions
    result["subject_like_count"] = subjects
    result["unique_element_local_names_sample"] = sorted(
        local_names
    )[:80]

    return result


def make_url(ps_name: str, ps_id: str) -> str:
    safe_id = quote(
        ps_id,
        safe="-._~",
    )
    return (
        "https://publications.europa.eu/resource/"
        f"{ps_name}/{safe_id}"
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06P3 - REAL CELLAR RDF NOTICE ENDPOINT ANATOMY"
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
    print("2. REAL CELLAR RDF PROBES")
    print("=" * 120)

    session = build_session()
    results = []

    try:
        for probe in PROBES:
            base_url = make_url(
                probe["ps_name"],
                probe["ps_id"],
            )

            for accept in ACCEPT_VARIANTS:
                print()
                print("-" * 120)
                print(probe["name"])
                print("URL:", base_url)
                print("Accept:", accept)

                row: dict[str, Any] = {
                    "name": probe["name"],
                    "ps_name": probe["ps_name"],
                    "ps_id": probe["ps_id"],
                    "request_url": base_url,
                    "accept": accept,
                    "status_code": None,
                    "final_url": None,
                    "content_type": None,
                    "content_length_header": None,
                    "response_bytes": None,
                    "http_ok": False,
                    "rdf_anatomy": None,
                    "body_prefix_hex": None,
                    "body_prefix_text": None,
                    "exception": None,
                }

                try:
                    response = session.get(
                        base_url,
                        timeout=(20, 180),
                        headers={
                            "Accept": accept,
                        },
                    )

                    row["status_code"] = response.status_code
                    row["final_url"] = response.url
                    row["content_type"] = (
                        response.headers.get("Content-Type")
                    )
                    row["content_length_header"] = (
                        response.headers.get("Content-Length")
                    )
                    row["response_bytes"] = len(response.content)

                    prefix = response.content[:160]
                    row["body_prefix_hex"] = prefix.hex()
                    row["body_prefix_text"] = prefix.decode(
                        "utf-8",
                        errors="replace",
                    )

                    response.raise_for_status()
                    row["http_ok"] = True
                    row["rdf_anatomy"] = xml_rdf_anatomy(
                        response.content
                    )

                except Exception as exc:
                    row["exception"] = {
                        "type": type(exc).__name__,
                        "message": str(exc),
                    }

                results.append(row)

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
        if row["http_ok"]
    ]

    rdf_xml_success = [
        row
        for row in successful
        if (
            row["rdf_anatomy"] is not None
            and row["rdf_anatomy"]["xml_parse_ok"]
            and row["rdf_anatomy"]["root_is_rdf_rdf"]
        )
    ]

    successes_by_probe: dict[str, list[str]] = {}

    for probe in PROBES:
        name = probe["name"]
        successes_by_probe[name] = [
            row["accept"]
            for row in rdf_xml_success
            if row["name"] == name
        ]

    observations = {
        "successful_http_probe_count":
            len(successful),

        "successful_rdf_xml_probe_count":
            len(rdf_xml_success),

        "rdf_xml_success_by_probe":
            successes_by_probe,

        "original_celex_rdf_available":
            any(
                row["name"] == "CRR original via CELEX"
                for row in rdf_xml_success
            ),

        "dora_celex_rdf_available":
            any(
                row["name"] == "DORA original via CELEX"
                for row in rdf_xml_success
            ),

        "consolidated_celex_rdf_available":
            any(
                row["name"] == "CRR consolidated via CELEX"
                for row in rdf_xml_success
            ),

        "consolidation_ps_rdf_available":
            any(
                row["name"]
                == "CRR consolidated via consolidation"
                for row in rdf_xml_success
            ),

        "plain_application_rdf_xml_works_somewhere":
            any(
                row["accept"] == "application/rdf+xml"
                for row in rdf_xml_success
            ),

        "tree_notice_works_somewhere":
            any(
                row["accept"]
                in {
                    "application/rdf+xml;notice=tree",
                    "application/rdf+xml;notice=non-inferred-tree",
                }
                for row in rdf_xml_success
            ),

        "content_types_seen":
            sorted({
                str(row["content_type"])
                for row in successful
            }),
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

        "at_least_one_cellar_http_probe_ok":
            len(successful) >= 1,

        "at_least_one_valid_rdf_xml_response":
            len(rdf_xml_success) >= 1,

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
            "Real Publications Office CELLAR RDF endpoint anatomy after P1-06P2. "
            "Probe official resource URIs with application/rdf+xml object/tree "
            "notice variants for original and consolidated identifiers. Determine "
            "whether RDF is a separate metadata-notice channel rather than an "
            "EUR-Lex document manifestation. No product contract is defined."
        ),

        "probes":
            results,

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
        "Overall P1-06P3 real CELLAR RDF anatomy:",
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
