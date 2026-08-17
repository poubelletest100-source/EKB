from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.chunking as chunking


EXPECTED_EXTERNAL = {
    ("Regulation", 2010, 1093),
    ("Regulation", 2019, 2033),
    ("Directive", 2013, 36),
    ("Directive", 2019, 2034),
    ("Decision", 2021, 1753),
    ("Regulation", 2002, 1606),
}


def write_json(
    path: Path,
    docs: list[dict],
) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(
            docs,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def main() -> int:
    print("=" * 120)
    print("P1-01B1 - STAGE4 PUBLIC API INTEGRATION - SYNTHETIC REGRESSION")
    print("=" * 120)

    docs = [
        {
            "text": (
                "### Article 255 : Synthetic reference article\n"
                "Regulation (EU) No 1093/2010 applies. "
                "Regulation (EU) 2019/2033 and Directive (EU) 2019/2034 "
                "also apply. Directive 2013/36/EU remains relevant. "
                "Decision (EU) 2021/1753 and Regulation (EC) No 1606/2002 "
                "are referenced. Regulation (EU) No 575/2013 is the "
                "source act itself. Regulation (EU) No 1093/2010 is "
                "mentioned a second time."
            ),
            "metadata": {
                "celex": "02013R0575-20260626",
                "Article_number": "255",
                "Article_Title": "Synthetic reference article",
            },
        },
        {
            "text": (
                "### Article 001 : Explicit CELEX control\n"
                "CELEX:32021D1753 remains supported."
            ),
            "metadata": {
                "celex": "02013R0575-20260626",
                "Article_number": "001",
                "Article_Title": "Explicit CELEX control",
            },
        },
    ]

    with tempfile.TemporaryDirectory(
        prefix="ekb_p1_01b1_"
    ) as temp_name:
        data_root = Path(
            temp_name
        )

        json_path = (
            data_root
            / "02013R0575-20260626"
            / "json"
            / "crr.json"
        )

        write_json(
            json_path,
            docs,
        )

        external_occurrences = (
            chunking.extract_external_reference_occurrences(
                json_path
            )
        )

        all_occurrences = (
            chunking.extract_external_reference_occurrences(
                json_path,
                include_self_references=True,
            )
        )

        targets = chunking.extract_external_references(
            json_path
        )

        collected = chunking.collect_all_references(
            data_root
        )

    self_occurrences = [
        occurrence
        for occurrence in all_occurrences
        if occurrence.is_self_reference
    ]

    repeated_1093 = [
        occurrence
        for occurrence in external_occurrences
        if occurrence.target_celex
        == "32010R1093"
    ]

    explicit_decision = [
        occurrence
        for occurrence in external_occurrences
        if occurrence.target_celex
        == "32021D1753"
        and occurrence.detection_pattern
        == "explicit_celex"
    ]

    checks = {
        "legacy_explicit_celex_parser_preserved":
            chunking._parse_celex_string(
                "32021D1753"
            )
            == (
                "Decision",
                2021,
                1753,
            ),

        "public_target_set_exact":
            targets
            == EXPECTED_EXTERNAL,

        "collect_all_references_exact":
            collected
            == EXPECTED_EXTERNAL,

        "self_reference_filtered_from_external_api":
            not any(
                occurrence.is_self_reference
                for occurrence in external_occurrences
            ),

        "self_reference_available_when_requested":
            len(
                self_occurrences
            )
            == 1
            and self_occurrences[
                0
            ].target_celex
            == "32013R0575",

        "duplicate_occurrences_preserved":
            len(
                repeated_1093
            )
            == 2,

        "duplicate_target_deduplicated":
            (
                "Regulation",
                2010,
                1093,
            )
            in targets
            and len(
                [
                    target
                    for target in targets
                    if target
                    == (
                        "Regulation",
                        2010,
                        1093,
                    )
                ]
            )
            == 1,

        "explicit_celex_preserved":
            len(
                explicit_decision
            )
            == 1,

        "provenance_source_article_preserved":
            all(
                occurrence.source_article
                in {
                    "255",
                    "001",
                }
                for occurrence in external_occurrences
            ),

        "provenance_source_celex_preserved":
            all(
                occurrence.source_celex
                == "02013R0575-20260626"
                for occurrence in external_occurrences
            ),

        "all_target_celex_roundtrip":
            {
                chunking._tuple_to_celex(
                    target
                )
                for target in targets
            }
            == {
                "32010R1093",
                "32019R2033",
                "32013L0036",
                "32019L2034",
                "32021D1753",
                "32002R1606",
            },
    }

    print()
    print("External occurrences:", len(external_occurrences))
    print("All occurrences     :", len(all_occurrences))
    print("Targets             :", sorted(targets))

    print()
    print("=" * 120)
    print("ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => {'PASS' if passed else 'FAIL'}"
        )

    overall = all(
        checks.values()
    )

    print()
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
