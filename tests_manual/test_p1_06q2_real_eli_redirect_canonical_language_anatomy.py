from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Any
from urllib.parse import urlparse

from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.http_client import build_session


PHASE = "P1-06Q2"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06q2"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "real_eli_redirect_canonical_language_anatomy.json"
)

P5_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06p5_rdf_object_tree_acquisition_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",

    "tests_manual/test_p1_06q_canonical_eli_redirect_language_source_anatomy.py":
        "800bb23879e0ae993a5813a9143fa314a90876511a8b6c85dd2a734738b38b2a",

    "P5/MANIFEST.json":
        "b132be0c8e0b370b10e84a8a8675d3fccdf9a01d0be741928cbee9dd1b0b3fd3",

    "P5/SHA256SUMS.txt":
        "b469e419cb90d3ed06326cebece9e6e375d1649d667d60eb0942d49b6a3ed37a",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "tests_manual/test_p1_06q_canonical_eli_redirect_language_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q_canonical_eli_redirect_language_source_anatomy.py",

    "P5/MANIFEST.json":
        P5_CHECKPOINT / "MANIFEST.json",

    "P5/SHA256SUMS.txt":
        P5_CHECKPOINT / "SHA256SUMS.txt",
}


PROBES = [
    {
        "name": "crr_original_persistent_eli",
        "kind": "original",
        "expected_eli":
            "http://data.europa.eu/eli/reg/2013/575/oj",
        "url":
            "http://data.europa.eu/eli/reg/2013/575/oj",
    },
    {
        "name": "crr_original_eurlex_unsuffixed",
        "kind": "original",
        "expected_eli":
            "http://data.europa.eu/eli/reg/2013/575/oj",
        "url":
            "https://eur-lex.europa.eu/eli/reg/2013/575/oj",
    },
    {
        "name": "crr_original_eurlex_eng",
        "kind": "original",
        "expected_eli":
            "http://data.europa.eu/eli/reg/2013/575/oj",
        "url":
            "https://eur-lex.europa.eu/eli/reg/2013/575/oj/eng",
    },
    {
        "name": "crr_consolidated_persistent_eli",
        "kind": "consolidated",
        "expected_eli":
            "http://data.europa.eu/eli/reg/2013/575/2026-06-26",
        "url":
            "http://data.europa.eu/eli/reg/2013/575/2026-06-26",
    },
    {
        "name": "crr_consolidated_eurlex_unsuffixed",
        "kind": "consolidated",
        "expected_eli":
            "http://data.europa.eu/eli/reg/2013/575/2026-06-26",
        "url":
            "https://eur-lex.europa.eu/eli/reg/2013/575/2026-06-26",
    },
    {
        "name": "crr_consolidated_eurlex_eng",
        "kind": "consolidated",
        "expected_eli":
            "http://data.europa.eu/eli/reg/2013/575/2026-06-26",
        "url":
            "https://eur-lex.europa.eu/eli/reg/2013/575/2026-06-26/eng",
    },
]


ELI_RE = re.compile(
    r"https?://data\.europa\.eu/eli/[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def normalize_eli(value: str | None) -> str | None:
    if value is None:
        return None

    value = value.strip().rstrip(
        '.,;)"\'<>'
    )

    if value.startswith(
        "https://data.europa.eu/eli/"
    ):
        value = (
            "http://data.europa.eu/eli/"
            + value.split(
                "https://data.europa.eu/eli/",
                1,
            )[1]
        )

    return value.rstrip("/")


def extract_html_signals(
    html: str,
) -> dict[str, Any]:
    soup = BeautifulSoup(
        html,
        "lxml",
    )

    html_tag = soup.find("html")

    html_lang = (
        html_tag.get("lang")
        if html_tag is not None
        else None
    )

    canonical_links = []

    for link in soup.find_all(
        "link",
        href=True,
    ):
        rel = link.get("rel") or []

        if isinstance(rel, str):
            rel_values = [
                rel.lower()
            ]
        else:
            rel_values = [
                str(value).lower()
                for value in rel
            ]

        if "canonical" in rel_values:
            canonical_links.append(
                link.get("href")
            )

    meta_signals = []

    for tag in soup.find_all("meta"):
        key = (
            tag.get("property")
            or tag.get("name")
            or tag.get("http-equiv")
        )

        content = (
            tag.get("content")
            or tag.get("resource")
        )

        if not key or not content:
            continue

        key_lower = str(
            key
        ).lower()

        if (
            "eli" in key_lower
            or "canonical" in key_lower
            or "language" in key_lower
        ):
            meta_signals.append(
                {
                    "key": key,
                    "content": content,
                }
            )

    href_elis = []

    for tag in soup.find_all(
        href=True
    ):
        href = str(
            tag.get("href")
        )

        if (
            "data.europa.eu/eli/"
            in href
        ):
            href_elis.append(
                href
            )

    text_matches = ELI_RE.findall(
        html
    )

    all_eli_candidates = []

    for value in (
        href_elis
        + text_matches
        + [
            row["content"]
            for row in meta_signals
            if "data.europa.eu/eli/" in str(
                row["content"]
            )
        ]
    ):
        normalized = normalize_eli(
            str(value)
        )

        if normalized:
            all_eli_candidates.append(
                normalized
            )

    unique_elis = sorted(
        set(all_eli_candidates)
    )

    return {
        "html_lang": html_lang,
        "canonical_links":
            canonical_links,
        "meta_signals":
            meta_signals[:50],
        "eli_candidates":
            unique_elis[:100],
    }


def run_probe(
    session,
    probe: dict[str, str],
) -> dict[str, Any]:
    requested_url = probe["url"]

    try:
        response = session.get(
            requested_url,
            timeout=(20, 120),
            headers={
                "Accept":
                    "text/html,application/xhtml+xml,*/*;q=0.8",
            },
        )

        response.raise_for_status()

        history = [
            {
                "status_code":
                    item.status_code,
                "url":
                    item.url,
                "location":
                    item.headers.get(
                        "Location"
                    ),
            }
            for item in response.history
        ]

        signals = extract_html_signals(
            response.text
        )

        expected_eli = normalize_eli(
            probe["expected_eli"]
        )

        candidate_match = (
            expected_eli
            in signals[
                "eli_candidates"
            ]
        )

        final_url = response.url

        return {
            **probe,
            "http_ok": True,
            "status_code":
                response.status_code,
            "history":
                history,
            "redirect_count":
                len(history),
            "final_url":
                final_url,
            "final_scheme":
                urlparse(
                    final_url
                ).scheme,
            "final_host":
                urlparse(
                    final_url
                ).netloc,
            "content_type":
                response.headers.get(
                    "Content-Type"
                ),
            "response_bytes":
                len(response.content),
            "html_signals":
                signals,
            "expected_eli_normalized":
                expected_eli,
            "expected_eli_seen_in_html":
                candidate_match,
            "requested_is_expected_eli":
                (
                    normalize_eli(
                        requested_url
                    )
                    == expected_eli
                ),
            "final_is_expected_eli":
                (
                    normalize_eli(
                        final_url
                    )
                    == expected_eli
                ),
            "final_has_eng_suffix":
                (
                    "/eng"
                    in urlparse(
                        final_url
                    ).path.lower()
                ),
            "exception":
                None,
        }

    except Exception as exc:
        return {
            **probe,
            "http_ok": False,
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
            "history": [],
            "redirect_count": 0,
            "final_url": None,
            "content_type": None,
            "response_bytes": None,
            "html_signals": None,
            "expected_eli_normalized":
                normalize_eli(
                    probe["expected_eli"]
                ),
            "expected_eli_seen_in_html":
                False,
            "requested_is_expected_eli":
                (
                    normalize_eli(
                        requested_url
                    )
                    == normalize_eli(
                        probe["expected_eli"]
                    )
                ),
            "final_is_expected_eli":
                False,
            "final_has_eng_suffix":
                False,
            "exception": {
                "type":
                    type(exc).__name__,
                "message":
                    str(exc),
            },
        }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06Q2 - REAL ELI REDIRECT / PERSISTENT IDENTIFIER / LANGUAGE ANATOMY"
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
    print("2. REAL HTTP PROBES")
    print("=" * 120)

    session = build_session()
    results = []

    try:
        for probe in PROBES:
            row = run_probe(
                session,
                probe,
            )

            results.append(
                row
            )

            print()
            print(
                "---",
                row["name"],
                "---",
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
        if row["http_ok"]
    ]

    persistent = [
        row
        for row in results
        if "persistent_eli"
        in row["name"]
    ]

    eurlex_eng = [
        row
        for row in results
        if row["name"].endswith(
            "_eurlex_eng"
        )
    ]

    eurlex_unsuffixed = [
        row
        for row in results
        if row["name"].endswith(
            "_eurlex_unsuffixed"
        )
    ]

    final_hashes = {
        name: digest(path)
        for name, path
        in HASH_PATHS.items()
    }

    observations = {
        "successful_probe_count":
            len(successful),

        "persistent_probe_count":
            len(persistent),

        "persistent_success_count":
            sum(
                row["http_ok"]
                for row in persistent
            ),

        "persistent_redirect_count_total":
            sum(
                row["redirect_count"]
                for row in persistent
            ),

        "persistent_final_hosts":
            sorted(
                {
                    row["final_host"]
                    for row in persistent
                    if row.get(
                        "final_host"
                    )
                }
            ),

        "persistent_expected_eli_seen_in_html_count":
            sum(
                row[
                    "expected_eli_seen_in_html"
                ]
                for row in persistent
            ),

        "persistent_final_is_expected_eli_count":
            sum(
                row[
                    "final_is_expected_eli"
                ]
                for row in persistent
            ),

        "eurlex_eng_success_count":
            sum(
                row["http_ok"]
                for row in eurlex_eng
            ),

        "eurlex_eng_final_has_eng_suffix_count":
            sum(
                row[
                    "final_has_eng_suffix"
                ]
                for row in eurlex_eng
            ),

        "eurlex_eng_expected_eli_seen_in_html_count":
            sum(
                row[
                    "expected_eli_seen_in_html"
                ]
                for row in eurlex_eng
            ),

        "eurlex_unsuffixed_success_count":
            sum(
                row["http_ok"]
                for row in eurlex_unsuffixed
            ),

        "eurlex_unsuffixed_html_lang_values":
            [
                (
                    row[
                        "html_signals"
                    ][
                        "html_lang"
                    ]
                    if row.get(
                        "html_signals"
                    )
                    else None
                )
                for row in eurlex_unsuffixed
            ],

        "content_types_seen":
            sorted(
                {
                    row["content_type"]
                    for row in successful
                    if row.get(
                        "content_type"
                    )
                }
            ),
    }

    checks = {
        "all_initial_hashes_exact":
            initial_hashes
            == EXPECTED_HASHES,

        "at_least_one_real_probe_ok":
            len(successful) >= 1,

        "at_least_one_original_probe_ok":
            any(
                row["http_ok"]
                and row["kind"]
                == "original"
                for row in results
            ),

        "at_least_one_consolidated_probe_ok":
            any(
                row["http_ok"]
                and row["kind"]
                == "consolidated"
                for row in results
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
        "phase": PHASE,

        "purpose": (
            "Real external anatomy of EU persistent ELI URIs, EUR-Lex ELI "
            "representation URLs, redirects, final URLs, HTML canonical/ELI "
            "signals and English-language behavior before defining any "
            "canonical-ELI persistence contract or product RED."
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
    print("3. CROSS-PROBE OBSERVATIONS")
    print("=" * 120)
    print(
        json.dumps(
            observations,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("4. ASSERTIONS")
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
    print("5. RESULT")
    print("=" * 120)
    print(
        "Failing checks:",
        failing,
    )
    print(
        "Overall P1-06Q2 real ELI/redirect/language anatomy:",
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
    raise SystemExit(main())
