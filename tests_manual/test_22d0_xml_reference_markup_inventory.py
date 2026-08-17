from __future__ import annotations

from collections import Counter
from pathlib import Path
import csv
import json
import re
import sys

from lxml import etree


PROJECT_ROOT = Path(__file__).resolve().parents[1]

EXPECTED_XML = "CL2013R0575EN0210010.0001.xml"

ORACLE_FILE = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22a"
    / "oracle_articles.json"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22d0"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

CSV_PATH = (
    OUTPUT_DIR
    / "reference_markup_elements.csv"
)

JSON_PATH = (
    OUTPUT_DIR
    / "reference_markup_summary.json"
)


print("=" * 120)
print("TEST 22d0 — INVENTAIRE DU MARKUP DE REFERENCES DANS LE XML FORMEX")
print("=" * 120)


# =============================================================================
# 1. XML
# =============================================================================

candidates = [
    path
    for path
    in PROJECT_ROOT.rglob(
        EXPECTED_XML
    )
    if path.is_file()
]


if not candidates:

    raise FileNotFoundError(
        EXPECTED_XML
    )


xml_path = candidates[0]


parser = etree.XMLParser(
    recover=False,
    huge_tree=True,
    remove_blank_text=False,
)


tree = etree.parse(
    str(
        xml_path
    ),
    parser,
)


root = tree.getroot()


print()
print(
    "XML :",
    xml_path,
)


# =============================================================================
# 2. ORACLE ARTICLE STATE
# =============================================================================

oracle_records = json.loads(
    ORACLE_FILE.read_text(
        encoding="utf-8"
    )
)


def oracle_state(
    item,
):

    if item[
        "ancestor_deleted"
    ]:

        return "DELETED"

    if item[
        "nested_in_article"
    ]:

        return "NESTED"

    return "ACTIVE"


oracle_state_by_id = {
    str(
        item[
            "identifier"
        ]
    ):
        oracle_state(
            item
        )

    for item
    in oracle_records
}


# =============================================================================
# 3. HELPERS
# =============================================================================

def local_name(
    node,
):

    if not isinstance(
        node.tag,
        str,
    ):
        return ""

    return (
        node.tag
        .rsplit(
            "}",
            1,
        )[-1]
        .upper()
    )


def attr_local_name(
    key,
):

    return (
        str(
            key
        )
        .rsplit(
            "}",
            1,
        )[-1]
        .upper()
    )


def nearest_article(
    node,
):

    current = node

    while current is not None:

        if (
            isinstance(
                current.tag,
                str,
            )
            and local_name(
                current
            )
            == "ARTICLE"
        ):

            identifier = (
                current.get(
                    "IDENTIFIER"
                )
                or current.get(
                    "identifier"
                )
                or ""
            )

            return str(
                identifier
            )

        current = (
            current.getparent()
        )

    return ""


def compact_text(
    node,
):

    value = "".join(
        node.itertext()
    )

    value = re.sub(
        r"\s+",
        " ",
        value,
    )

    return value.strip()


CELEX_RE = re.compile(
    r"\b[0-9]\d{4}[A-Z]\d+\b",
    re.IGNORECASE,
)

URL_RE = re.compile(
    r"https?://",
    re.IGNORECASE,
)


# =============================================================================
# 4. INVENTAIRE TOUS TAGS
# =============================================================================

all_tag_counts = Counter()


for node in tree.iter():

    if not isinstance(
        node.tag,
        str,
    ):
        continue

    all_tag_counts[
        local_name(
            node
        )
    ] += 1


print()
print("=" * 120)
print("1. XML GLOBAL")
print("=" * 120)

print(
    "Tags distincts :",
    len(
        all_tag_counts
    ),
)

print(
    "ARTICLE :",
    all_tag_counts.get(
        "ARTICLE",
        0,
    ),
)


# =============================================================================
# 5. ELEMENTS POTENTIELLEMENT LIES AUX REFERENCES
# =============================================================================

TAG_HINTS = (
    "REF",
    "CIT",
    "CELEX",
    "LINK",
    "HREF",
)

ATTRIBUTE_HINTS = (
    "REF",
    "CELEX",
    "HREF",
    "URI",
    "URL",
    "LINK",
)


records = []

interesting_tag_counts = Counter()

interesting_attribute_counts = Counter()

article_state_counts = Counter()


for node in tree.iter():

    if not isinstance(
        node.tag,
        str,
    ):
        continue


    name = local_name(
        node
    )


    attrs = {
        attr_local_name(
            key
        ):
            str(
                value
            )

        for key, value
        in node.attrib.items()
    }


    tag_interesting = any(
        hint in name
        for hint in TAG_HINTS
    )


    interesting_attrs = {}


    for key, value in (
        attrs.items()
    ):

        key_interesting = any(
            hint in key
            for hint in ATTRIBUTE_HINTS
        )

        value_interesting = bool(
            CELEX_RE.search(
                value
            )
            or URL_RE.search(
                value
            )
        )


        if (
            key_interesting
            or value_interesting
        ):

            interesting_attrs[
                key
            ] = value

            interesting_attribute_counts[
                key
            ] += 1


    if (
        not tag_interesting
        and not interesting_attrs
    ):

        continue


    article_id = nearest_article(
        node
    )


    article_state = (
        oracle_state_by_id.get(
            article_id,
            "OUTSIDE_ARTICLE",
        )
        if article_id
        else "OUTSIDE_ARTICLE"
    )


    text = compact_text(
        node
    )


    xml_snippet = etree.tostring(
        node,
        encoding="unicode",
        with_tail=False,
    )


    record = {
        "tag":
            name,

        "article_id":
            article_id,

        "article_state":
            article_state,

        "parent_tag":
            (
                local_name(
                    node.getparent()
                )
                if node.getparent()
                is not None
                else ""
            ),

        "xpath":
            tree.getpath(
                node
            ),

        "attributes":
            json.dumps(
                attrs,
                ensure_ascii=False,
            ),

        "interesting_attributes":
            json.dumps(
                interesting_attrs,
                ensure_ascii=False,
            ),

        "text":
            text,

        "text_preview":
            text[:500],

        "xml_preview":
            xml_snippet[:1000],
    }


    records.append(
        record
    )


    interesting_tag_counts[
        name
    ] += 1


    article_state_counts[
        article_state
    ] += 1


# =============================================================================
# 6. TAGS DONT LE NOM CONTIENT EXPLICITEMENT REF/CIT/CELEX/LINK
# =============================================================================

named_reference_tags = {
    name:
        count

    for name, count
    in all_tag_counts.items()

    if any(
        hint in name
        for hint in TAG_HINTS
    )
}


print()
print("=" * 120)
print("2. TAGS REFERENCE-LIKE")
print("=" * 120)


if named_reference_tags:

    for name, count in sorted(
        named_reference_tags.items(),
        key=lambda item: (
            -item[1],
            item[0],
        ),
    ):

        print(
            f"{name:<40}",
            count,
        )

else:

    print(
        "Aucun tag dont le nom contient "
        "REF / CIT / CELEX / LINK / HREF."
    )


# =============================================================================
# 7. ATTRIBUTS REFERENCE-LIKE
# =============================================================================

print()
print("=" * 120)
print("3. ATTRIBUTS REFERENCE-LIKE")
print("=" * 120)


if interesting_attribute_counts:

    for key, count in (
        interesting_attribute_counts
        .most_common()
    ):

        print(
            f"{key:<40}",
            count,
        )

else:

    print(
        "Aucun attribut structurel de référence détecté."
    )


# =============================================================================
# 8. EXEMPLES PAR TAG
# =============================================================================

print()
print("=" * 120)
print("4. EXEMPLES")
print("=" * 120)


examples_by_tag = {}


for record in records:

    tag = record[
        "tag"
    ]

    examples_by_tag.setdefault(
        tag,
        []
    )

    if len(
        examples_by_tag[
            tag
        ]
    ) < 5:

        examples_by_tag[
            tag
        ].append(
            record
        )


for tag in sorted(
    examples_by_tag
):

    print()
    print("-" * 120)

    print(
        tag,
        "=>",
        interesting_tag_counts[
            tag
        ],
        "occurrence(s)"
    )


    for item in (
        examples_by_tag[
            tag
        ]
    ):

        print()

        print(
            " ARTICLE :",
            item[
                "article_id"
            ],
            "|",
            item[
                "article_state"
            ],
        )

        print(
            " PARENT  :",
            item[
                "parent_tag"
            ],
        )

        print(
            " ATTRS   :",
            item[
                "attributes"
            ],
        )

        print(
            " TEXT    :",
            repr(
                item[
                    "text_preview"
                ]
            ),
        )


# =============================================================================
# 9. ENACTING.TERMS — SIGNAL TEXTUEL
# =============================================================================

enacting = None


for node in tree.iter():

    if (
        isinstance(
            node.tag,
            str,
        )
        and local_name(
            node
        )
        == "ENACTING.TERMS"
    ):

        enacting = node
        break


if enacting is not None:

    enacting_text = "".join(
        enacting.itertext()
    )

else:

    enacting_text = ""


text_signal = {
    "explicit_celex_occurrences":
        len(
            CELEX_RE.findall(
                enacting_text
            )
        ),

    "article_word_occurrences":
        len(
            re.findall(
                r"\bArticles?\b",
                enacting_text,
                re.IGNORECASE,
            )
        ),

    "regulation_word_occurrences":
        len(
            re.findall(
                r"\bRegulations?\b",
                enacting_text,
                re.IGNORECASE,
            )
        ),

    "directive_word_occurrences":
        len(
            re.findall(
                r"\bDirectives?\b",
                enacting_text,
                re.IGNORECASE,
            )
        ),

    "decision_word_occurrences":
        len(
            re.findall(
                r"\bDecisions?\b",
                enacting_text,
                re.IGNORECASE,
            )
        ),
}


print()
print("=" * 120)
print("5. SIGNAL TEXTUEL DANS ENACTING.TERMS")
print("=" * 120)


for key, value in (
    text_signal.items()
):

    print(
        key,
        "=>",
        value,
    )


# =============================================================================
# 10. DISTRIBUTION PAR ETAT ARTICLE
#
# Attention :
# ceci classe selon l'état GLOBAL de l'ARTICLE T22a.
# Cela ne filtre pas encore une sous-zone DELETED
# située à l'intérieur d'un ARTICLE actif.
# =============================================================================

print()
print("=" * 120)
print("6. LOCALISATION DES ELEMENTS REFERENCE-LIKE")
print("=" * 120)


print(
    dict(
        article_state_counts
    )
)


# =============================================================================
# 11. CSV
# =============================================================================

fieldnames = [
    "tag",
    "article_id",
    "article_state",
    "parent_tag",
    "xpath",
    "attributes",
    "interesting_attributes",
    "text",
    "text_preview",
    "xml_preview",
]


with CSV_PATH.open(
    "w",
    newline="",
    encoding="utf-8-sig",
) as handle:

    writer = csv.DictWriter(
        handle,
        fieldnames=fieldnames,
    )

    writer.writeheader()

    writer.writerows(
        records
    )


# =============================================================================
# 12. JSON
# =============================================================================

payload = {
    "xml":
        str(
            xml_path
        ),

    "all_tag_count":
        len(
            all_tag_counts
        ),

    "article_count":
        all_tag_counts.get(
            "ARTICLE",
            0,
        ),

    "oracle_active_articles":
        sum(
            1
            for value
            in oracle_state_by_id.values()
            if value
            == "ACTIVE"
        ),

    "named_reference_tags":
        dict(
            sorted(
                named_reference_tags.items()
            )
        ),

    "interesting_attribute_counts":
        dict(
            interesting_attribute_counts
        ),

    "interesting_record_count":
        len(
            records
        ),

    "article_state_counts":
        dict(
            article_state_counts
        ),

    "text_signal":
        text_signal,

    "examples_by_tag": {
        tag:
            values

        for tag, values
        in examples_by_tag.items()
    },
}


JSON_PATH.write_text(
    json.dumps(
        payload,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


# =============================================================================
# 13. ASSERTIONS DE BASE
# =============================================================================

checks = {
    "xml_articles_790":
        all_tag_counts.get(
            "ARTICLE",
            0,
        )
        == 790,

    "oracle_active_737":
        sum(
            1
            for value
            in oracle_state_by_id.values()
            if value
            == "ACTIVE"
        )
        == 737,
}


print()
print("=" * 120)
print("7. ASSERTIONS")
print("=" * 120)


for key, value in (
    checks.items()
):

    print(
        key,
        "=>",
        "PASS"
        if value
        else "FAIL",
    )


print()
print("=" * 120)
print("8. OUTPUTS")
print("=" * 120)

print(
    "CSV :",
    CSV_PATH,
)

print(
    "JSON :",
    JSON_PATH,
)


print()
print("=" * 120)

if all(
    checks.values()
):

    print(
        "TEST 22d0 : DIAGNOSTIC COMPLETE — "
        "inventaire du markup de références disponible."
    )

else:

    print(
        "TEST 22d0 : ATTENTION — "
        "un invariant XML antérieur a changé."
    )

print("=" * 120)
print("FIN")
print("=" * 120)