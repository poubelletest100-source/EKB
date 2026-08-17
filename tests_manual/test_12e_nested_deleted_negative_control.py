from pathlib import Path
import sys
import json
import re
import unicodedata

from lxml import etree


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config


REG_ID = "02013R0575-20260626"

base_dir = (
    config.DATA_PATH
    / config.INPUTS_FOLDER
    / REG_ID
)

xml_dir = base_dir / "xml"

main_xml = next(
    p for p in xml_dir.glob("*.xml")
    if not p.name.endswith(".doc.xml")
)

json_path = (
    base_dir
    / "json"
    / f"{REG_ID}.json"
)


# ================================================================
# OUTILS
# ================================================================

def normalize(value):

    return re.sub(
        r"\s+",
        " ",
        unicodedata.normalize(
            "NFKC",
            str(value or ""),
        ),
    ).strip()


def tokens(value):

    return re.findall(
        r"[a-z0-9]+",
        normalize(value).casefold(),
    )


def token_blob(value):

    return " ".join(
        tokens(value)
    )


def canonical_article(value):

    value = str(
        value or ""
    ).strip()

    if not value:
        return None

    match = re.fullmatch(
        r"0*(\d+)([A-Za-z]*)",
        value,
    )

    if not match:
        return value.upper()

    return (
        str(int(match.group(1)))
        + match.group(2).upper()
    )


def parse_attrs(payload):

    return {
        key.upper(): value
        for key, value in re.findall(
            r'([A-Za-z0-9_.-]+)\s*=\s*["\'](.*?)["\']',
            payload or "",
        )
    }


def strip_xml(fragment):

    fragment = re.sub(
        r"<\?.*?\?>",
        " ",
        fragment,
        flags=re.DOTALL,
    )

    fragment = re.sub(
        r"<[^>]+>",
        " ",
        fragment,
        flags=re.DOTALL,
    )

    return normalize(
        fragment
    )


# ================================================================
# LOAD
# ================================================================

parser = etree.XMLParser(
    recover=True,
    remove_blank_text=False,
)

tree = etree.parse(
    str(main_xml),
    parser,
)

data = json.loads(
    json_path.read_text(
        encoding="utf-8"
    )
)


json_articles = {}

for item in data:

    metadata = item.get(
        "metadata",
        {}
    )

    identifier = canonical_article(
        metadata.get(
            "Article_number"
        )
    )

    if identifier:

        json_articles[
            identifier
        ] = item.get(
            "text",
            ""
        )


PI_RE = re.compile(
    r"""
    <\?
    (CLG\.MDFO|CLG\.MDFC)
    \s*
    (.*?)
    \?>
    """,
    flags=re.DOTALL | re.VERBOSE,
)


# ================================================================
# AUDIT
# ================================================================

results = []

articles = tree.xpath(
    "//ENACTING.TERMS//ARTICLE"
)


for article in articles:

    raw_id = article.get(
        "IDENTIFIER"
    )

    article_id = canonical_article(
        raw_id
    )

    json_text = json_articles.get(
        article_id
    )

    if json_text is None:
        continue


    article_xml = etree.tostring(
        article,
        encoding="unicode",
    )


    events = []


    for match in PI_RE.finditer(
        article_xml
    ):

        events.append(
            {
                "target": (
                    match
                    .group(1)
                    .upper()
                ),
                "attrs": parse_attrs(
                    match.group(2)
                ),
                "start": match.start(),
                "end": match.end(),
            }
        )


    intervals = []


    for index, opening in enumerate(
        events
    ):

        if (
            opening["target"]
            != "CLG.MDFO"
        ):
            continue


        open_id = (
            opening["attrs"]
            .get("ID")
        )

        expected_close = (
            opening["attrs"]
            .get("IDREF")
        )


        closing = None


        for candidate in events[
            index + 1:
        ]:

            if (
                candidate["target"]
                != "CLG.MDFC"
            ):
                continue


            if (
                expected_close
                and candidate[
                    "attrs"
                ].get("ID")
                == expected_close
            ):

                closing = candidate
                break


            if (
                open_id
                and candidate[
                    "attrs"
                ].get("IDREF")
                == open_id
            ):

                closing = candidate
                break


        if closing is None:
            continue


        intervals.append(
            {
                "action": (
                    opening[
                        "attrs"
                    ].get(
                        "ACTION",
                        ""
                    ).upper()
                ),
                "open_id": open_id,
                "active_doc": (
                    opening[
                        "attrs"
                    ].get(
                        "ACTIVE.DOC"
                    )
                ),
                "active_loc": (
                    opening[
                        "attrs"
                    ].get(
                        "ACTIVE.LOC"
                    )
                ),
                "start": (
                    opening["start"]
                ),
                "content_start": (
                    opening["end"]
                ),
                "content_end": (
                    closing["start"]
                ),
                "end": (
                    closing["end"]
                ),
            }
        )


    # ============================================================
    # TROUVER LES MODIFICATIONS IMBRIQUEES DANS UN DELETED
    # ============================================================

    for deleted in intervals:

        if (
            deleted["action"]
            != "DELETED"
        ):
            continue


        nested = [
            candidate
            for candidate
            in intervals
            if (
                candidate["start"]
                > deleted["start"]
                and candidate["end"]
                < deleted["end"]
            )
        ]


        for child in nested:

            fragment = article_xml[
                child["content_start"]:
                child["content_end"]
            ]

            text = strip_xml(
                fragment
            )

            child_tokens = tokens(
                text
            )


            json_tokens = token_blob(
                json_text
            )


            signatures = []


            if child_tokens:

                size = min(
                    20,
                    len(child_tokens),
                )

                starts = [
                    0
                ]


                if (
                    len(child_tokens)
                    > size * 2
                ):

                    starts.append(
                        len(child_tokens)
                        // 2
                        - size // 2
                    )


                if (
                    len(child_tokens)
                    > size
                ):

                    starts.append(
                        len(child_tokens)
                        - size
                    )


                seen = set()


                for start in starts:

                    signature = " ".join(
                        child_tokens[
                            start:
                            start + size
                        ]
                    )

                    if signature in seen:
                        continue

                    seen.add(
                        signature
                    )

                    signatures.append(
                        signature
                    )


            found = [
                signature
                for signature
                in signatures
                if signature
                in json_tokens
            ]


            results.append(
                {
                    "article": raw_id,

                    "deleted_id": (
                        deleted[
                            "open_id"
                        ]
                    ),

                    "deleted_doc": (
                        deleted[
                            "active_doc"
                        ]
                    ),

                    "deleted_loc": (
                        deleted[
                            "active_loc"
                        ]
                    ),

                    "nested_action": (
                        child[
                            "action"
                        ]
                    ),

                    "nested_id": (
                        child[
                            "open_id"
                        ]
                    ),

                    "nested_doc": (
                        child[
                            "active_doc"
                        ]
                    ),

                    "nested_loc": (
                        child[
                            "active_loc"
                        ]
                    ),

                    "tokens": len(
                        child_tokens
                    ),

                    "signatures": (
                        signatures
                    ),

                    "found": found,

                    "text": text,
                }
            )


# ================================================================
# OUTPUT
# ================================================================

print("=" * 120)
print("CONTROLE DES DELETED AVEC MODIFICATIONS IMBRIQUEES")
print("=" * 120)

print()
print(
    "Cas trouvés :",
    len(results),
)


for index, item in enumerate(
    results,
    start=1,
):

    print()
    print("=" * 120)

    print(
        "CAS",
        index,
    )

    print("=" * 120)

    print(
        "Article :",
        item[
            "article"
        ],
    )

    print()

    print(
        "DELETED ID   :",
        item[
            "deleted_id"
        ],
    )

    print(
        "DELETED DOC  :",
        item[
            "deleted_doc"
        ],
    )

    print(
        "DELETED LOC  :",
        item[
            "deleted_loc"
        ],
    )

    print()

    print(
        "NESTED ACTION:",
        item[
            "nested_action"
        ],
    )

    print(
        "NESTED ID    :",
        item[
            "nested_id"
        ],
    )

    print(
        "NESTED DOC   :",
        item[
            "nested_doc"
        ],
    )

    print(
        "NESTED LOC   :",
        item[
            "nested_loc"
        ],
    )

    print(
        "Tokens       :",
        item[
            "tokens"
        ],
    )

    print()

    print(
        "Signatures testées :",
        len(
            item[
                "signatures"
            ]
        ),
    )

    print(
        "Signatures présentes JSON :",
        len(
            item[
                "found"
            ]
        ),
    )


    if item["found"]:

        print()
        print(
            "STATUT : FUITE"
        )

        for signature in item[
            "found"
        ]:

            print(
                "  FOUND:",
                signature,
            )

    else:

        print()
        print(
            "STATUT : NON RETROUVE"
        )


    print()
    print(
        "Texte du bloc imbriqué :"
    )

    print(
        item[
            "text"
        ][:3000]
    )


print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "Total cas imbriqués :",
    len(results),
)

print(
    "Cas avec contenu retrouvé :",
    sum(
        1
        for item in results
        if item[
            "found"
        ]
    ),
)

print(
    "Cas sans contenu retrouvé :",
    sum(
        1
        for item in results
        if not item[
            "found"
        ]
    ),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)