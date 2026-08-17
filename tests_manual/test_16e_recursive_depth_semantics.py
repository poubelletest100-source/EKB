from pathlib import Path
import sys
import json
import tempfile


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.chunking as chunking


CHAIN = {
    "32020R0002": "32020R0003",
    "32020R0003": "32020R0004",
    "32020R0004": "32020R0005",
    "32020R0005": "32020R0006",
    "32020R0006": None,
}


def celex_to_tuple(celex):

    parsed = (
        chunking._parse_celex_string(
            celex
        )
    )

    if parsed is None:
        raise ValueError(
            celex
        )

    return parsed


def create_source(
    data_path,
):

    json_dir = (
        data_path
        / "SOURCE"
        / "json"
    )

    json_dir.mkdir(
        parents=True
    )

    (
        json_dir
        / "SOURCE.json"
    ).write_text(
        json.dumps(
            [
                {
                    "metadata": {
                        "Article_number": "1",
                    },
                    "text": (
                        "Root refers to "
                        "CELEX:32020R0002"
                    ),
                }
            ],
            indent=2,
        ),
        encoding="utf-8",
    )


def execute(
    max_depth,
):

    print()
    print("=" * 120)
    print(
        "MAX_DEPTH =",
        max_depth,
    )
    print("=" * 120)


    with tempfile.TemporaryDirectory() as tmp:

        tmp_root = Path(
            tmp
        )

        data_path = (
            tmp_root
            / "input"
        )

        data_path.mkdir()

        create_source(
            data_path
        )


        old_data_path = (
            config.DATA_PATH
        )

        old_inputs = (
            config.INPUTS_FOLDER
        )


        original_scrape = (
            chunking.eli_scraper.scrape_from_tuple
        )

        original_parse = (
            chunking.xml_parser.process_all_regulations_parallel
        )

        original_chunk = (
            chunking.chunk_json_file
        )


        scrape_order = []
        parse_order = []


        def fake_scrape(
            ref,
            proxies=None,
            output_path=None,
        ):

            celex = (
                chunking._tuple_to_celex(
                    ref
                )
            )

            scrape_order.append(
                celex
            )

            (
                Path(output_path)
                / celex
            ).mkdir(
                parents=True,
                exist_ok=True,
            )

            print(
                "[SCRAPE]",
                celex,
            )

            return True


        def fake_parser(
            path,
            regulation_ids=None,
            **kwargs,
        ):

            regulation_ids = list(
                regulation_ids
                or []
            )

            parse_order.extend(
                regulation_ids
            )


            for celex in regulation_ids:

                target_dir = (
                    Path(path)
                    / celex
                    / "json"
                )

                target_dir.mkdir(
                    parents=True,
                    exist_ok=True,
                )


                next_celex = (
                    CHAIN.get(
                        celex
                    )
                )


                text = (
                    ""
                    if next_celex is None
                    else (
                        f"This document refers "
                        f"to CELEX:{next_celex}"
                    )
                )


                (
                    target_dir
                    / f"{celex}.json"
                ).write_text(
                    json.dumps(
                        [
                            {
                                "metadata": {
                                    "Article_number": "1",
                                },
                                "text": text,
                            }
                        ],
                        indent=2,
                    ),
                    encoding="utf-8",
                )


                print(
                    "[PARSE]",
                    celex,
                    "->",
                    next_celex,
                )


            return {
                celex: 1
                for celex
                in regulation_ids
            }


        def fake_chunk(
            json_path,
            output_path=None,
        ):

            return []


        try:

            config.DATA_PATH = (
                tmp_root
            )

            config.INPUTS_FOLDER = (
                "input"
            )


            chunking.eli_scraper.scrape_from_tuple = (
                fake_scrape
            )

            chunking.xml_parser.process_all_regulations_parallel = (
                fake_parser
            )

            chunking.chunk_json_file = (
                fake_chunk
            )


            summary = (
                chunking.run_recursive_references(
                    proxies={},
                    max_depth=max_depth,
                )
            )


            known = sorted(
                chunking._known_regulation_ids(
                    data_path
                )
            )


            print()
            print(
                "Scrape order :",
                scrape_order,
            )

            print(
                "Parse order :",
                parse_order,
            )

            print(
                "Known final :",
                known,
            )

            print(
                "Summary :",
                summary,
            )


            return {
                "scrape_order": scrape_order,
                "parse_order": parse_order,
                "known": known,
                "summary": summary,
            }


        finally:

            config.DATA_PATH = (
                old_data_path
            )

            config.INPUTS_FOLDER = (
                old_inputs
            )

            chunking.eli_scraper.scrape_from_tuple = (
                original_scrape
            )

            chunking.xml_parser.process_all_regulations_parallel = (
                original_parse
            )

            chunking.chunk_json_file = (
                original_chunk
            )


print("=" * 120)
print("TEST 16e — SEMANTIQUE MAX_DEPTH")
print("=" * 120)


results = {}


for depth in [
    1,
    2,
    3,
    4,
    5,
    6,
]:

    results[
        depth
    ] = execute(
        depth
    )


print()
print("=" * 120)
print("SYNTHESE")
print("=" * 120)


for depth, result in (
    results.items()
):

    print()

    print(
        "MAX_DEPTH =",
        depth,
    )

    print(
        "  Documents téléchargés :",
        result[
            "scrape_order"
        ],
    )

    print(
        "  Nombre :",
        len(
            result[
                "scrape_order"
            ]
        ),
    )

    print(
        "  Summary keys :",
        list(
            result[
                "summary"
            ].keys()
        ),
    )


print()
print("=" * 120)
print("INTERPRETATION")
print("=" * 120)

print(
    "Si MAX_DEPTH compte la racine comme profondeur 1,"
)

print(
    "alors MAX_DEPTH=4 doit permettre exactement "
    "3 vagues récursives : B, C, D."
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)