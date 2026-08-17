from __future__ import annotations

from pathlib import Path
import json
import sys
import tempfile
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.chunking as chunking
import modules.xml_parser as xml_parser


CRR_XML = (
    ROOT
    / "data"
    / "input_before_fullrun_20260814_2005"
    / "02013R0575-20260626"
    / "xml"
    / "CL2013R0575EN0210010.0001.xml"
)


EXPECTED_EXTERNAL_CELEX = {
    "31983L0349",
    "31986L0635",
    "31994L0019",
    "31998L0026",
    "32002L0087",
    "32002R1606",
    "32003R1745",
    "32004D0010",
    "32004L0039",
    "32004L0109",
    "32004R0883",
    "32006L0048",
    "32006L0049",
    "32006R1893",
    "32008L0048",
    "32008R1126",
    "32009L0065",
    "32009L0138",
    "32009R0987",
    "32009R1060",
    "32010R1092",
    "32010R1093",
    "32010R1094",
    "32010R1095",
    "32011L0061",
    "32011R0182",
    "32011R1205",
    "32012R0648",
    "32013L0034",
    "32013L0036",
    "32013R1024",
    "32014L0049",
    "32014L0059",
    "32014L0065",
    "32014R0680",
    "32014R0806",
    "32014R0909",
    "32015L2366",
    "32016L2341",
    "32016R0679",
    "32017R2402",
    "32018R0848",
    "32019L2034",
    "32019L2162",
    "32019R1238",
    "32019R2033",
    "32020R0852",
    "32021R0451",
    "32021R0637",
    "32023R1114",
    "32023R2859",
}


def parse_current_crr() -> list[dict]:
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

    return xml_parser.RegDocument(
        soup,
        source_file=CRR_XML.name,
    ).dump()


def main() -> int:
    print("=" * 120)
    print("P1-01B2 - REAL CRR STAGE4 INTEGRATION REGRESSION")
    print("=" * 120)

    if not CRR_XML.exists():
        print(
            f"ERROR: frozen CRR XML not found: {CRR_XML}"
        )
        return 2

    documents = parse_current_crr()

    with tempfile.TemporaryDirectory(
        prefix="ekb_p1_01b2_"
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

        json_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        json_path.write_text(
            json.dumps(
                documents,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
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

    target_celex = {
        chunking._tuple_to_celex(
            target
        )
        for target in targets
    }

    collected_celex = {
        chunking._tuple_to_celex(
            target
        )
        for target in collected
    }

    self_occurrences = [
        occurrence
        for occurrence in all_occurrences
        if occurrence.is_self_reference
    ]

    title_external = [
        occurrence
        for occurrence in external_occurrences
        if occurrence.source_section
        == "TITLE"
    ]

    body_external = [
        occurrence
        for occurrence in external_occurrences
        if occurrence.source_section
        == "BODY"
    ]

    missing = sorted(
        EXPECTED_EXTERNAL_CELEX
        - target_celex
    )

    unexpected = sorted(
        target_celex
        - EXPECTED_EXTERNAL_CELEX
    )

    checks = {
        "stage3_documents_738":
            len(
                documents
            )
            == 738,

        "external_occurrences_614":
            len(
                external_occurrences
            )
            == 614,

        "body_external_occurrences_610":
            len(
                body_external
            )
            == 610,

        "title_external_occurrences_4":
            len(
                title_external
            )
            == 4,

        "all_occurrences_626":
            len(
                all_occurrences
            )
            == 626,

        "self_occurrences_12":
            len(
                self_occurrences
            )
            == 12,

        "target_count_51":
            len(
                targets
            )
            == 51,

        "target_celex_exact":
            target_celex
            == EXPECTED_EXTERNAL_CELEX,

        "collect_all_references_exact":
            collected_celex
            == EXPECTED_EXTERNAL_CELEX,

        "no_missing_target":
            not missing,

        "no_unexpected_target":
            not unexpected,

        "crr_self_target_not_external":
            "32013R0575"
            not in target_celex,

        "article_255_regulation_1093_present":
            any(
                occurrence.source_article
                == "255"
                and occurrence.target_celex
                == "32010R1093"
                for occurrence in external_occurrences
            ),

        "legacy_targets_present":
            {
                "31983L0349",
                "31986L0635",
                "31994L0019",
                "31998L0026",
            }.issubset(
                target_celex
            ),
    }

    print()
    print("External occurrences:", len(external_occurrences))
    print("BODY occurrences    :", len(body_external))
    print("TITLE occurrences   :", len(title_external))
    print("Self occurrences    :", len(self_occurrences))
    print("External targets    :", len(targets))
    print("Missing targets     :", missing)
    print("Unexpected targets  :", unexpected)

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
