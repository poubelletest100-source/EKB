from __future__ import annotations

from pathlib import Path
import sys

from bs4 import BeautifulSoup


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
from modules import eli_scraper


CASES = [
    (
        "32022R2060",
        "http://data.europa.eu/eli/reg_del/2022/2060/oj",
        "http://data.europa.eu/eli/reg_del/2025/878/oj",
    ),
    (
        "32016R0099",
        "http://data.europa.eu/eli/reg_impl/2016/99/oj",
        "http://data.europa.eu/eli/reg_impl/2025/790/oj",
    ),
    (
        "32022R1210",
        "http://data.europa.eu/eli/reg_impl/2022/1210/oj",
        "http://data.europa.eu/eli/reg_impl/2026/1291/oj",
    ),
    (
        "32016R0098",
        "http://data.europa.eu/eli/reg_del/2016/98/oj",
        "http://data.europa.eu/eli/reg_del/2025/791/oj",
    ),
    (
        "32021R0931",
        "http://data.europa.eu/eli/reg_del/2021/931/oj",
        "http://data.europa.eu/eli/reg_del/2025/855/oj",
    ),
]

REPEATS = 5


print("=" * 120)
print("TEST 21c4 — is_in_force_eli / EXACT vs WRONG")
print("=" * 120)


def inspect_resource(
    label: str,
    url: str,
):
    print()
    print("-" * 120)
    print(label)
    print("URL :", url)

    session = eli_scraper.build_session(
        proxies=None
    )

    try:

        response = session.get(
            url,
            timeout=config.REQUEST_TIMEOUT,
            headers={
                "Accept":
                    "text/html,application/xhtml+xml,*/*;q=0.8"
            },
        )

        print(
            "HTTP STATUS :",
            response.status_code,
        )

        print(
            "FINAL URL :",
            response.url,
        )

        print(
            "REDIRECTS :",
            [
                (
                    item.status_code,
                    item.url,
                    item.headers.get("Location"),
                )
                for item in response.history
            ],
        )

        print(
            "CONTENT-TYPE :",
            response.headers.get(
                "Content-Type"
            ),
        )

        soup = BeautifulSoup(
            response.text,
            "lxml",
        )

        resources = (
            eli_scraper
            ._legal_resources(
                soup
            )
        )

        print(
            "LegalResource count :",
            len(resources),
        )

        for index, resource in enumerate(
            resources,
            start=1,
        ):
            print(
                f"  [{index}]",
                resource,
            )


        meta = soup.find(
            "meta",
            attrs={
                "property": "eli:in_force"
            },
        )

        print(
            "eli:in_force meta exists :",
            meta is not None,
        )

        if meta is not None:

            print(
                "meta resource :",
                meta.get("resource"),
            )

            print(
                "meta content :",
                meta.get("content"),
            )

            print(
                "meta value :",
                meta.get("value"),
            )


        print()
        print(
            "is_in_force_eli repeated :"
        )

        values = []

        for iteration in range(
            1,
            REPEATS + 1,
        ):

            try:

                value = (
                    eli_scraper
                    .is_in_force_eli(
                        url,
                        proxies=None,
                    )
                )

                error = None

            except Exception as exc:

                value = None
                error = repr(exc)


            values.append(
                value
            )

            print(
                f"  RUN {iteration}:",
                value,
                "| error=",
                error,
            )


        return values

    finally:

        session.close()


# =============================================================================
# CAS
# =============================================================================

all_results = {}


for celex, exact, wrong in CASES:

    print()
    print()
    print("=" * 120)
    print("CASE :", celex)
    print("=" * 120)

    exact_values = inspect_resource(
        "EXACT",
        exact,
    )

    wrong_values = inspect_resource(
        "WRONG",
        wrong,
    )

    all_results[celex] = {
        "exact": exact_values,
        "wrong": wrong_values,
    }


# =============================================================================
# SYNTHÈSE
# =============================================================================

print()
print()
print("=" * 120)
print("SYNTHÈSE")
print("=" * 120)


for celex, result in all_results.items():

    exact_true = sum(
        value is True
        for value in result["exact"]
    )

    exact_false = sum(
        value is False
        for value in result["exact"]
    )

    exact_none = sum(
        value is None
        for value in result["exact"]
    )

    wrong_true = sum(
        value is True
        for value in result["wrong"]
    )

    wrong_false = sum(
        value is False
        for value in result["wrong"]
    )

    wrong_none = sum(
        value is None
        for value in result["wrong"]
    )


    print()
    print(celex)

    print(
        "  EXACT -> True:",
        exact_true,
        "False:",
        exact_false,
        "Error:",
        exact_none,
    )

    print(
        "  WRONG -> True:",
        wrong_true,
        "False:",
        wrong_false,
        "Error:",
        wrong_none,
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)