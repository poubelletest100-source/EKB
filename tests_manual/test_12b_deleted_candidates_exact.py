from pathlib import Path
import sys
import json
import re
import unicodedata
from collections import Counter, defaultdict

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


def blob(value):
    return " ".join(tokens(value))


def canonical_article(value):

    value = str(value or "").strip()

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


def attrs(payload):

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

    return normalize(fragment)


# ---------------------------------------------------------------------
# LOAD
# ---------------------------------------------------------------------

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


# ---------------------------------------------------------------------
# REGEX PI
# ---------------------------------------------------------------------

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


# ---------------------------------------------------------------------
# AUDIT
# ---------------------------------------------------------------------

articles = tree.xpath(
    "//ENACTING.TERMS//ARTICLE"
)


deleted_total = 0

deleted_with_nested = 0

nested_actions = Counter()

nested_blocks_total = 0

nested_blocks_in_json = 0

articles_affected = set()

details = []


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
                "target": match.group(1).upper(),
                "attrs": attrs(
                    match.group(2)
                ),
                "start": match.start(),
                "end": match.end(),
            }
        )


    # --------------------------------------------------------------
    # Construire les intervalles exacts ID/IDREF
    # --------------------------------------------------------------

    intervals = []


    for i, event in enumerate(events):

        if event["target"] != "CLG.MDFO":
            continue

        open_id = event[
            "attrs"
        ].get(
            "ID"
        )

        close_id = event[
            "attrs"
        ].get(
            "IDREF"
        )

        close = None


        for candidate in events[
            i + 1:
        ]:

            if (
                candidate["target"]
                != "CLG.MDFC"
            ):
                continue

            if (
                close_id
                and candidate[
                    "attrs"
                ].get("ID")
                == close_id
            ):

                close = candidate
                break

            if (
                open_id
                and candidate[
                    "attrs"
                ].get("IDREF")
                == open_id
            ):

                close = candidate
                break


        if close is None:
            continue


        intervals.append(
            {
                "action": (
                    event[
                        "attrs"
                    ].get(
                        "ACTION",
                        ""
                    ).upper()
                ),
                "open_id": open_id,
                "active_doc": event[
                    "attrs"
                ].get(
                    "ACTIVE.DOC"
                ),
                "active_loc": event[
                    "attrs"
                ].get(
                    "ACTIVE.LOC"
                ),
                "start": event[
                    "start"
                ],
                "content_start": event[
                    "end"
                ],
                "content_end": close[
                    "start"
                ],
                "end": close[
                    "end"
                ],
            }
        )


    # --------------------------------------------------------------
    # DELETED
    # --------------------------------------------------------------

    for deleted in intervals:

        if deleted[
            "action"
        ] != "DELETED":
            continue


        deleted_total += 1


        nested = [
            interval
            for interval in intervals
            if (
                interval[
                    "start"
                ]
                > deleted[
                    "start"
                ]
                and interval[
                    "end"
                ]
                < deleted[
                    "end"
                ]
            )
        ]


        if not nested:
            continue


        deleted_with_nested += 1


        for nested_interval in nested:

            action = nested_interval[
                "action"
            ]

            nested_actions[
                action
            ] += 1

            nested_blocks_total += 1


            nested_fragment = article_xml[
                nested_interval[
                    "content_start"
                ]:
                nested_interval[
                    "content_end"
                ]
            ]


            nested_text = strip_xml(
                nested_fragment
            )

            nested_tokens = tokens(
                nested_text
            )


            # Trop court = non discriminant.
            if len(
                nested_tokens
            ) < 12:

                continue


            json_blob = blob(
                json_text
            )


            # Jusqu'à 3 signatures :
            # début / milieu / fin.
            size = min(
                20,
                len(nested_tokens),
            )

            starts = [
                0
            ]

            if len(
                nested_tokens
            ) > size * 2:

                starts.append(
                    len(nested_tokens)
                    // 2
                    - size // 2
                )

            if len(
                nested_tokens
            ) > size:

                starts.append(
                    len(nested_tokens)
                    - size
                )


            signatures = []

            seen = set()


            for start in starts:

                sig_tokens = tuple(
                    nested_tokens[
                        start:start + size
                    ]
                )

                if sig_tokens in seen:
                    continue

                seen.add(
                    sig_tokens
                )

                signatures.append(
                    " ".join(
                        sig_tokens
                    )
                )


            found = [
                signature
                for signature
                in signatures
                if signature
                in json_blob
            ]


            if found:

                nested_blocks_in_json += 1

                articles_affected.add(
                    raw_id
                )

                details.append(
                    {
                        "article": raw_id,
                        "deleted_id": deleted[
                            "open_id"
                        ],
                        "deleted_doc": deleted[
                            "active_doc"
                        ],
                        "deleted_loc": deleted[
                            "active_loc"
                        ],
                        "nested_action": action,
                        "nested_id": nested_interval[
                            "open_id"
                        ],
                        "nested_doc": nested_interval[
                            "active_doc"
                        ],
                        "nested_loc": nested_interval[
                            "active_loc"
                        ],
                        "tokens": len(
                            nested_tokens
                        ),
                        "found": found,
                        "text": nested_text,
                    }
                )


# ---------------------------------------------------------------------
# RESULTATS
# ---------------------------------------------------------------------

print("=" * 120)
print("AUDIT GLOBAL DES MODIFICATIONS IMBRIQUEES DANS DELETED")
print("=" * 120)

print()
print(
    "Zones DELETED :",
    deleted_total,
)

print(
    "Zones DELETED contenant "
    "au moins une autre modification :",
    deleted_with_nested,
)

print(
    "Modifications imbriquées totales :",
    nested_blocks_total,
)


print()
print(
    "Actions imbriquées :"
)

for action, count in (
    nested_actions.most_common()
):

    print(
        f"{action:<30}",
        count,
    )


print()
print(
    "Blocs imbriqués retrouvés "
    "dans le JSON :",
    nested_blocks_in_json,
)

print(
    "Articles concernés :",
    len(
        articles_affected
    ),
)

print(
    "Liste articles :",
    sorted(
        articles_affected
    ),
)


print()
print("=" * 120)
print("DETAIL DES BLOCS RETROUVES")
print("=" * 120)


for item in details:

    print()
    print("-" * 120)

    print(
        "Article :",
        item["article"],
    )

    print(
        "DELETED :",
        item["deleted_id"],
        item["deleted_doc"],
        item["deleted_loc"],
    )

    print(
        "NESTED :",
        item["nested_action"],
        item["nested_id"],
        item["nested_doc"],
        item["nested_loc"],
    )

    print(
        "Tokens :",
        item["tokens"],
    )

    print()
    print(
        "Signatures retrouvées :"
    )

    for signature in item[
        "found"
    ]:

        print(
            "  ",
            signature,
        )

    print()
    print(
        "Texte imbriqué :"
    )

    print(
        item["text"][:2500]
    )


print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "DELETED total :",
    deleted_total,
)

print(
    "DELETED avec modifications imbriquées :",
    deleted_with_nested,
)

print(
    "Blocs imbriqués présents dans JSON :",
    nested_blocks_in_json,
)

print(
    "Articles contaminés potentiels :",
    len(
        articles_affected
    ),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)