from __future__ import annotations

from collections import Counter
from pathlib import Path
from unicodedata import normalize
import csv
import hashlib
import json
import re
import sys

from bs4 import (
    BeautifulSoup,
    NavigableString,
    ProcessingInstruction,
    Tag,
)
from lxml import etree


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from modules import xml_parser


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
    / "test_22b"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

CSV_PATH = (
    OUTPUT_DIR
    / "article_comparison.csv"
)

JSON_PATH = (
    OUTPUT_DIR
    / "summary.json"
)


print("=" * 120)
print("TEST 22b — XML FORMEX vs EKB_RPC vs NOTEBOOK PARSER")
print("=" * 120)


# =============================================================================
# 1. XML SOURCE
# =============================================================================

candidates = [
    p
    for p in PROJECT_ROOT.rglob(EXPECTED_XML)
    if p.is_file()
]


if not candidates:

    raise FileNotFoundError(
        EXPECTED_XML
    )


xml_path = candidates[0]


print()
print(
    "XML :",
    xml_path,
)


xml_content = xml_path.read_text(
    encoding="utf-8"
)


# =============================================================================
# 2. ORACLE T22a/T22a3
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


oracle_by_id = {
    str(
        item[
            "identifier"
        ]
    ): {
        **item,
        "state":
            oracle_state(
                item
            ),
    }
    for item in oracle_records
}


oracle_ids = set(
    oracle_by_id
)


active_ids = {
    key
    for key, item
    in oracle_by_id.items()
    if item[
        "state"
    ]
    == "ACTIVE"
}


deleted_ids = {
    key
    for key, item
    in oracle_by_id.items()
    if item[
        "state"
    ]
    == "DELETED"
}


nested_ids = {
    key
    for key, item
    in oracle_by_id.items()
    if item[
        "state"
    ]
    == "NESTED"
}


print()
print("=" * 120)
print("ORACLE")
print("=" * 120)

print(
    "XML ARTICLE :",
    len(
        oracle_ids
    ),
)

print(
    "ACTIVE :",
    len(
        active_ids
    ),
)

print(
    "DELETED :",
    len(
        deleted_ids
    ),
)

print(
    "NESTED :",
    len(
        nested_ids
    ),
)


# =============================================================================
# 3. INVENTAIRE XML NATIF — TITRES
# =============================================================================

lxml_parser = etree.XMLParser(
    recover=False,
    huge_tree=True,
    remove_blank_text=False,
)


tree = etree.parse(
    str(
        xml_path
    ),
    lxml_parser,
)


def lname(
    node,
):

    if not isinstance(
        node.tag,
        str,
    ):
        return ""

    if "}" in node.tag:
        return node.tag.rsplit(
            "}",
            1,
        )[1].upper()

    return node.tag.upper()


def direct_child(
    node,
    name,
):

    name = name.upper()

    for child in node:

        if (
            isinstance(
                child.tag,
                str,
            )
            and lname(
                child
            )
            == name
        ):

            return child

    return None


def node_text(
    node,
):

    if node is None:
        return ""

    return "".join(
        node.itertext()
    ).strip()


xml_article_info = {}


for node in tree.iter():

    if lname(
        node
    ) != "ARTICLE":
        continue

    identifier = str(
        node.get(
            "IDENTIFIER"
        )
        or node.get(
            "identifier"
        )
        or ""
    )

    title_node = direct_child(
        node,
        "TI.ART",
    )

    subtitle_node = direct_child(
        node,
        "STI.ART",
    )

    title = normalize(
        "NFKD",
        node_text(
            title_node
        ),
    )

    subtitle = normalize(
        "NFKD",
        node_text(
            subtitle_node
        ),
    )


    xml_article_info[
        identifier
    ] = {
        "title":
            title,
        "subtitle":
            subtitle,
        "article_title":
            title
            + " : "
            + subtitle,
        "raw_itertext_length":
            len(
                "".join(
                    node.itertext()
                )
            ),
        "xpath":
            tree.getpath(
                node
            ),
    }


print()
print(
    "XML identifiers inventoriés :",
    len(
        xml_article_info
    ),
)


# =============================================================================
# 4. EKB_RPC RUNTIME
# =============================================================================

soup_ekb = BeautifulSoup(
    xml_content,
    "lxml",
)


ekb_doc = (
    xml_parser
    .RegDocument(
        soup_ekb
    )
)


ekb_dump_all = (
    ekb_doc.dump()
)


# PREAMBLE synthétique exclu de cette comparaison
ekb_dump = [
    item
    for item in ekb_dump_all
    if str(
        item.get(
            "metadata",
            {},
        ).get(
            "Article_number",
            "",
        )
    )
    != "PREAMBLE"
]


ekb_by_id = {
    str(
        item[
            "metadata"
        ].get(
            "Article_number",
            "",
        )
    ):
        item

    for item in ekb_dump

    if item.get(
        "metadata",
        {},
    ).get(
        "Article_number"
    )
}


ekb_ids = set(
    ekb_by_id
)


print()
print("=" * 120)
print("EKB_RPC")
print("=" * 120)

print(
    "Articles :",
    len(
        ekb_dump
    ),
)

print(
    "IDs uniques :",
    len(
        ekb_ids
    ),
)


# =============================================================================
# 5. NOTEBOOK PARSER — RÉPLIQUE FIDÈLE DU CODE DU PDF
#
# Scope volontaire :
# - textTag
# - genericTag
# - article
# - division
# - corps ENACTING.TERMS
#
# Annexes / preamble exclus pour comparaison article-to-article.
# =============================================================================

class NotebookTextTag:

    def __init__(
        self,
        soup,
    ):

        self.soup = soup


    def __str__(
        self,
    ):

        return str(
            self.soup
        )


class NotebookGenericTag:

    def __init__(
        self,
        soup,
        level=0,
    ):

        self.tabTag = []
        self.tagType = ""
        self.level = level


        if getattr(
            soup,
            "name",
            None,
        ) == "item":

            self.level += 1


        if type(
            soup
        ) is NavigableString:

            self.tabTag.append(
                NotebookTextTag(
                    soup
                )
            )

            self.tagType = "TXT"


        elif type(
            soup
        ) is Tag:

            self.tagType = (
                soup.name
            )


            if self.tagType not in [
                "note",
            ]:

                isToDelete = False


                for tag in (
                    soup.contents
                ):

                    if type(
                        tag
                    ) is ProcessingInstruction:

                        isToDelete = (
                            'ACTION="DELETED"'
                            in str(
                                tag
                            )
                        )


                    elif not isToDelete:

                        self.tabTag.append(
                            NotebookGenericTag(
                                tag,
                                self.level,
                            )
                        )


    def __str__(
        self,
    ):

        resStr = ""


        if (
            self.tagType
            == "quot.start"
        ):

            resStr += "‘"


        if (
            self.tagType
            == "quot.end"
        ):

            resStr += "’"


        if (
            self.tagType
            == "no.p"
        ):

            resStr += (
                "\t"
                * self.level
            )


        if self.tagType in [
            "item",
            "parag",
        ]:

            resStr += "\n"


        for tag in (
            self.tabTag
        ):

            resStr += str(
                tag
            )


        if self.tagType in [
            "parag",
            "p",
            "alinea",
        ]:

            resStr += "\n"


        if self.tagType in [
            "no.p",
            "no.parag",
        ]:

            resStr += " "


        return resStr


class NotebookArticle:

    def __init__(
        self,
        soup,
        level=0,
    ):

        self.tabTag = []

        self.title = ""
        self.subtitle = ""

        self.level = level

        isToDelete = False

        self.artNum = (
            soup.attrs.get(
                "identifier",
                "",
            )
        )


        for tag in (
            soup.contents
        ):

            if (
                getattr(
                    tag,
                    "name",
                    None,
                )
                == "ti.art"
            ):

                self.title = normalize(
                    "NFKD",
                    tag.get_text(
                        strip=True
                    ),
                )


            elif (
                getattr(
                    tag,
                    "name",
                    None,
                )
                == "sti.art"
            ):

                self.subtitle = normalize(
                    "NFKD",
                    tag.get_text(
                        strip=True
                    ),
                )


            elif type(
                tag
            ) is ProcessingInstruction:

                isToDelete = (
                    'ACTION="DELETED"'
                    in str(
                        tag
                    )
                )


            else:

                if not isToDelete:

                    self.tabTag.append(
                        NotebookGenericTag(
                            tag,
                            level,
                        )
                    )


    def __str__(
        self,
    ):

        return self.dumpText(
            True,
            (
                "#",
                " ",
            ),
        )


    def dumpText(
        self,
        dumpFull=False,
        TitleChar=(
            "\t",
            "",
        ),
    ):

        resStr = (
            TitleChar[0]
            * (
                self.level
                + 1
            )
        )

        resStr += (
            TitleChar[1]
        )

        resStr += (
            self.title
            + " : "
            + self.subtitle
            + "\r\n"
        )


        if dumpFull:

            for tag in (
                self.tabTag
            ):

                resStr += str(
                    tag
                )


        resStr += "\n"

        return resStr


    def dump(
        self,
    ):

        text = str(
            self
        )


        return [
            {
                "text":
                    text,

                "text_length":
                    len(
                        text
                    ),

                "metadata": {
                    "Article_number":
                        self.artNum,

                    "Article_Title":
                        (
                            self.title
                            + " : "
                            + self.subtitle
                        ),
                },
            }
        ]


class NotebookDivision:

    def __init__(
        self,
        soup,
        level=0,
    ):

        self.tabTag = []

        self.title = ""
        self.subtitle = ""

        self.level = level

        isToDelete = False


        for tag in (
            soup.contents
        ):

            if (
                getattr(
                    tag,
                    "name",
                    None,
                )
                == "title"
            ):

                self.title = (
                    tag.ti.p.get_text(
                        strip=True
                    )
                    if (
                        tag.ti
                        and tag.ti.p
                    )
                    else ""
                )


                if (
                    tag.sti
                    is not None
                ):

                    self.subtitle = (
                        tag.sti.p.get_text(
                            strip=True
                        )
                        if tag.sti.p
                        else ""
                    )


            elif (
                getattr(
                    tag,
                    "name",
                    None,
                )
                == "article"
                and not isToDelete
            ):

                self.tabTag.append(
                    NotebookArticle(
                        tag,
                        level + 1,
                    )
                )


            elif type(
                tag
            ) is ProcessingInstruction:

                isToDelete = (
                    'ACTION="DELETED"'
                    in str(
                        tag
                    )
                )


            elif (
                getattr(
                    tag,
                    "name",
                    None,
                )
                == "division"
            ):

                # Fidèle au notebook :
                # aucune condition not isToDelete
                # sur les sous-divisions.
                self.tabTag.append(
                    NotebookDivision(
                        tag,
                        level + 1,
                    )
                )


    def dump(
        self,
    ):

        outList = []


        for tag in (
            self.tabTag
        ):

            listToAdd = (
                tag.dump()
            )


            if listToAdd:

                for subDict in (
                    listToAdd
                ):

                    subDict[
                        "metadata"
                    ][
                        "level "
                        + str(
                            self.level
                            + 1
                        )
                    ] = (
                        self.title
                        + " : "
                        + self.subtitle
                    )


                outList.extend(
                    listToAdd
                )


        return outList


def notebook_parse(
    soup,
):

    legal_soup = (
        soup.find(
            "enacting.terms"
        )
    )


    out = []


    if legal_soup is None:

        return out


    # Reproduction de la structure document/division/article
    # utilisée par le notebook pour le corps normatif.
    #
    # Le notebook n'établit pas d'état global DELETED
    # à ce niveau.
    for tag in (
        legal_soup.contents
    ):

        name = getattr(
            tag,
            "name",
            None,
        )


        if name == "division":

            out.extend(
                NotebookDivision(
                    tag
                ).dump()
            )


        elif name == "article":

            out.extend(
                NotebookArticle(
                    tag
                ).dump()
            )


    return out


soup_notebook = BeautifulSoup(
    xml_content,
    "lxml",
)


notebook_dump = notebook_parse(
    soup_notebook
)


notebook_by_id = {
    str(
        item[
            "metadata"
        ].get(
            "Article_number",
            "",
        )
    ):
        item

    for item in notebook_dump

    if item.get(
        "metadata",
        {},
    ).get(
        "Article_number"
    )
}


notebook_ids = set(
    notebook_by_id
)


print()
print("=" * 120)
print("NOTEBOOK")
print("=" * 120)

print(
    "Articles :",
    len(
        notebook_dump
    ),
)

print(
    "IDs uniques :",
    len(
        notebook_ids
    ),
)


# =============================================================================
# 6. CLASSIFICATION CONTRE ORACLE
# =============================================================================

def classify_parser(
    ids,
):

    return {
        "active_present":
            sorted(
                active_ids
                & ids
            ),

        "active_missing":
            sorted(
                active_ids
                - ids
            ),

        "deleted_present":
            sorted(
                deleted_ids
                & ids
            ),

        "deleted_absent":
            sorted(
                deleted_ids
                - ids
            ),

        "nested_promoted":
            sorted(
                nested_ids
                & ids
            ),

        "unknown":
            sorted(
                ids
                - oracle_ids
            ),
    }


ekb_class = classify_parser(
    ekb_ids
)


notebook_class = classify_parser(
    notebook_ids
)


print()
print("=" * 120)
print("CLASSIFICATION vs XML ORACLE")
print("=" * 120)


def print_classification(
    name,
    result,
):

    print()
    print(
        name
    )

    print(
        "  Active présents :",
        len(
            result[
                "active_present"
            ]
        ),
    )

    print(
        "  Active manquants :",
        len(
            result[
                "active_missing"
            ]
        ),
        result[
            "active_missing"
        ],
    )

    print(
        "  DELETED présents à tort :",
        len(
            result[
                "deleted_present"
            ]
        ),
        result[
            "deleted_present"
        ],
    )

    print(
        "  DELETED absents :",
        len(
            result[
                "deleted_absent"
            ]
        ),
    )

    print(
        "  NESTED promus :",
        len(
            result[
                "nested_promoted"
            ]
        ),
        result[
            "nested_promoted"
        ],
    )

    print(
        "  Unknown :",
        len(
            result[
                "unknown"
            ]
        ),
        result[
            "unknown"
        ],
    )


print_classification(
    "EKB_RPC",
    ekb_class,
)

print_classification(
    "NOTEBOOK",
    notebook_class,
)


# =============================================================================
# 7. EKB vs NOTEBOOK — SETS
# =============================================================================

only_ekb = sorted(
    ekb_ids
    - notebook_ids
)


only_notebook = sorted(
    notebook_ids
    - ekb_ids
)


common_ids = sorted(
    ekb_ids
    & notebook_ids
)


print()
print("=" * 120)
print("EKB_RPC ↔ NOTEBOOK — IDENTIFIANTS")
print("=" * 120)

print(
    "Common :",
    len(
        common_ids
    ),
)

print(
    "Only EKB :",
    len(
        only_ekb
    ),
    only_ekb,
)

print(
    "Only notebook :",
    len(
        only_notebook
    ),
    only_notebook,
)


# =============================================================================
# 8. NORMALISATION TEXTE
# =============================================================================

def canonical_text(
    value,
):

    value = normalize(
        "NFC",
        str(
            value
            or ""
        ),
    )

    value = value.replace(
        "\r\n",
        "\n",
    ).replace(
        "\r",
        "\n",
    )

    # Cette version ne sert qu'à distinguer
    # formatage blanc vs différence sémantique.
    value = re.sub(
        r"[ \t]+",
        " ",
        value,
    )

    value = re.sub(
        r"\n+",
        "\n",
        value,
    )

    return value.strip()


def sha256_text(
    value,
):

    return hashlib.sha256(
        str(
            value
        ).encode(
            "utf-8"
        )
    ).hexdigest()


# =============================================================================
# 9. TEXT / TITLE / HIERARCHY COMPARISON
# =============================================================================

exact_text_same = 0
canonical_text_same = 0
title_same = 0
hierarchy_same = 0

text_differences = []
title_differences = []
hierarchy_differences = []


def level_metadata(
    item,
):

    return {
        key:
            value
        for key, value
        in item.get(
            "metadata",
            {},
        ).items()
        if str(
            key
        ).startswith(
            "level "
        )
    }


for article_id in (
    common_ids
):

    ekb_item = (
        ekb_by_id[
            article_id
        ]
    )

    nb_item = (
        notebook_by_id[
            article_id
        ]
    )


    ekb_text = (
        ekb_item.get(
            "text",
            "",
        )
    )

    nb_text = (
        nb_item.get(
            "text",
            "",
        )
    )


    if (
        ekb_text
        == nb_text
    ):

        exact_text_same += 1


    elif (
        canonical_text(
            ekb_text
        )
        == canonical_text(
            nb_text
        )
    ):

        canonical_text_same += 1


    else:

        text_differences.append(
            article_id
        )


    ekb_title = (
        ekb_item[
            "metadata"
        ].get(
            "Article_Title",
            "",
        )
    )

    nb_title = (
        nb_item[
            "metadata"
        ].get(
            "Article_Title",
            "",
        )
    )


    if (
        ekb_title
        == nb_title
    ):

        title_same += 1

    else:

        title_differences.append(
            article_id
        )


    ekb_levels = (
        level_metadata(
            ekb_item
        )
    )

    nb_levels = (
        level_metadata(
            nb_item
        )
    )


    if (
        ekb_levels
        == nb_levels
    ):

        hierarchy_same += 1

    else:

        hierarchy_differences.append(
            article_id
        )


print()
print("=" * 120)
print("EKB_RPC ↔ NOTEBOOK — CONTENU")
print("=" * 120)

print(
    "Text exact same :",
    exact_text_same,
    "/",
    len(
        common_ids
    ),
)

print(
    "Text canonical-only same :",
    canonical_text_same,
)

print(
    "Text real differences :",
    len(
        text_differences
    ),
)

print(
    "Title same :",
    title_same,
    "/",
    len(
        common_ids
    ),
)

print(
    "Hierarchy same :",
    hierarchy_same,
    "/",
    len(
        common_ids
    ),
)


if text_differences:

    print()
    print(
        "Premières différences texte :",
        text_differences[
            :30
        ],
    )


if title_differences:

    print()
    print(
        "Différences titres :",
        title_differences[
            :30
        ],
    )


if hierarchy_differences:

    print()
    print(
        "Différences hiérarchie :",
        hierarchy_differences[
            :30
        ],
    )


# =============================================================================
# 10. TITRES PAR RAPPORT AU XML
# =============================================================================

ekb_xml_title_mismatches = []
nb_xml_title_mismatches = []


for article_id in (
    active_ids
):

    xml_info = (
        xml_article_info.get(
            article_id
        )
    )

    if not xml_info:
        continue


    xml_title = (
        xml_info[
            "article_title"
        ]
    )


    if article_id in (
        ekb_by_id
    ):

        ekb_title = (
            ekb_by_id[
                article_id
            ][
                "metadata"
            ].get(
                "Article_Title",
                "",
            )
        )


        if (
            ekb_title
            != xml_title
        ):

            ekb_xml_title_mismatches.append(
                article_id
            )


    if article_id in (
        notebook_by_id
    ):

        nb_title = (
            notebook_by_id[
                article_id
            ][
                "metadata"
            ].get(
                "Article_Title",
                "",
            )
        )


        if (
            nb_title
            != xml_title
        ):

            nb_xml_title_mismatches.append(
                article_id
            )


print()
print("=" * 120)
print("TITRES vs XML")
print("=" * 120)

print(
    "EKB title mismatches actifs :",
    len(
        ekb_xml_title_mismatches
    ),
)

print(
    ekb_xml_title_mismatches[
        :30
    ],
)

print(
    "Notebook title mismatches actifs :",
    len(
        nb_xml_title_mismatches
    ),
)

print(
    nb_xml_title_mismatches[
        :30
    ],
)


# =============================================================================
# 11. ARTICLE-BY-ARTICLE LEDGER
# =============================================================================

fieldnames = [
    "article_id",
    "oracle_state",
    "xml_title",
    "xml_subtitle",
    "xml_raw_itertext_length",
    "xml_xpath",

    "ekb_present",
    "notebook_present",

    "ekb_title",
    "notebook_title",

    "ekb_text_length",
    "notebook_text_length",

    "ekb_text_sha256",
    "notebook_text_sha256",

    "text_exact_same",
    "text_canonical_same",

    "title_ekb_vs_notebook_same",
    "title_ekb_vs_xml_same",
    "title_notebook_vs_xml_same",

    "hierarchy_same",

    "flags",
]


rows = []


for article_id in sorted(
    oracle_ids
    | ekb_ids
    | notebook_ids
):

    xml_info = (
        xml_article_info.get(
            article_id,
            {},
        )
    )

    oracle_info = (
        oracle_by_id.get(
            article_id,
            {},
        )
    )

    ekb_item = (
        ekb_by_id.get(
            article_id
        )
    )

    nb_item = (
        notebook_by_id.get(
            article_id
        )
    )


    ekb_text = (
        ekb_item.get(
            "text",
            "",
        )
        if ekb_item
        else ""
    )

    nb_text = (
        nb_item.get(
            "text",
            "",
        )
        if nb_item
        else ""
    )


    ekb_title = (
        ekb_item[
            "metadata"
        ].get(
            "Article_Title",
            "",
        )
        if ekb_item
        else ""
    )


    nb_title = (
        nb_item[
            "metadata"
        ].get(
            "Article_Title",
            "",
        )
        if nb_item
        else ""
    )


    xml_title_full = (
        xml_info.get(
            "article_title",
            "",
        )
    )


    flags = []


    state = oracle_info.get(
        "state",
        "UNKNOWN",
    )


    if (
        state
        == "ACTIVE"
        and not ekb_item
    ):

        flags.append(
            "EKB_ACTIVE_MISSING"
        )


    if (
        state
        == "ACTIVE"
        and not nb_item
    ):

        flags.append(
            "NOTEBOOK_ACTIVE_MISSING"
        )


    if (
        state
        == "DELETED"
        and ekb_item
    ):

        flags.append(
            "EKB_STALE_DELETED"
        )


    if (
        state
        == "DELETED"
        and nb_item
    ):

        flags.append(
            "NOTEBOOK_STALE_DELETED"
        )


    if (
        ekb_item
        and nb_item
        and canonical_text(
            ekb_text
        )
        != canonical_text(
            nb_text
        )
    ):

        flags.append(
            "TEXT_DIFFERENCE"
        )


    rows.append(
        {
            "article_id":
                article_id,

            "oracle_state":
                state,

            "xml_title":
                xml_info.get(
                    "title",
                    "",
                ),

            "xml_subtitle":
                xml_info.get(
                    "subtitle",
                    "",
                ),

            "xml_raw_itertext_length":
                xml_info.get(
                    "raw_itertext_length",
                    "",
                ),

            "xml_xpath":
                xml_info.get(
                    "xpath",
                    "",
                ),

            "ekb_present":
                bool(
                    ekb_item
                ),

            "notebook_present":
                bool(
                    nb_item
                ),

            "ekb_title":
                ekb_title,

            "notebook_title":
                nb_title,

            "ekb_text_length":
                len(
                    ekb_text
                )
                if ekb_item
                else "",

            "notebook_text_length":
                len(
                    nb_text
                )
                if nb_item
                else "",

            "ekb_text_sha256":
                sha256_text(
                    ekb_text
                )
                if ekb_item
                else "",

            "notebook_text_sha256":
                sha256_text(
                    nb_text
                )
                if nb_item
                else "",

            "text_exact_same":
                (
                    ekb_text
                    == nb_text
                )
                if (
                    ekb_item
                    and nb_item
                )
                else "",

            "text_canonical_same":
                (
                    canonical_text(
                        ekb_text
                    )
                    == canonical_text(
                        nb_text
                    )
                )
                if (
                    ekb_item
                    and nb_item
                )
                else "",

            "title_ekb_vs_notebook_same":
                (
                    ekb_title
                    == nb_title
                )
                if (
                    ekb_item
                    and nb_item
                )
                else "",

            "title_ekb_vs_xml_same":
                (
                    ekb_title
                    == xml_title_full
                )
                if ekb_item
                else "",

            "title_notebook_vs_xml_same":
                (
                    nb_title
                    == xml_title_full
                )
                if nb_item
                else "",

            "hierarchy_same":
                (
                    level_metadata(
                        ekb_item
                    )
                    == level_metadata(
                        nb_item
                    )
                )
                if (
                    ekb_item
                    and nb_item
                )
                else "",

            "flags":
                " | ".join(
                    flags
                ),
        }
    )


with CSV_PATH.open(
    "w",
    newline="",
    encoding="utf-8-sig",
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=fieldnames,
    )

    writer.writeheader()
    writer.writerows(
        rows
    )


# =============================================================================
# 12. SYNTHÈSE JSON
# =============================================================================

summary = {
    "xml_path":
        str(
            xml_path
        ),

    "oracle": {
        "articles":
            len(
                oracle_ids
            ),

        "active":
            len(
                active_ids
            ),

        "deleted":
            len(
                deleted_ids
            ),

        "nested":
            len(
                nested_ids
            ),
    },

    "ekb": {
        "articles":
            len(
                ekb_dump
            ),

        "unique_ids":
            len(
                ekb_ids
            ),

        "active_missing":
            ekb_class[
                "active_missing"
            ],

        "deleted_present":
            ekb_class[
                "deleted_present"
            ],

        "nested_promoted":
            ekb_class[
                "nested_promoted"
            ],
    },

    "notebook": {
        "articles":
            len(
                notebook_dump
            ),

        "unique_ids":
            len(
                notebook_ids
            ),

        "active_missing":
            notebook_class[
                "active_missing"
            ],

        "deleted_present":
            notebook_class[
                "deleted_present"
            ],

        "nested_promoted":
            notebook_class[
                "nested_promoted"
            ],
    },

    "ekb_vs_notebook": {
        "common_ids":
            len(
                common_ids
            ),

        "only_ekb":
            only_ekb,

        "only_notebook":
            only_notebook,

        "text_exact_same":
            exact_text_same,

        "text_canonical_only_same":
            canonical_text_same,

        "text_real_differences":
            text_differences,

        "title_differences":
            title_differences,

        "hierarchy_differences":
            hierarchy_differences,
    },

    "titles_vs_xml": {
        "ekb_active_mismatches":
            ekb_xml_title_mismatches,

        "notebook_active_mismatches":
            nb_xml_title_mismatches,
    },
}


JSON_PATH.write_text(
    json.dumps(
        summary,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


# =============================================================================
# 13. ASSERTIONS DE L'ORACLE ET DE LA BASELINE
#
# Pas d'assertion sur les résultats notebook inconnus :
# le but est précisément de les découvrir.
# =============================================================================

checks = {
    "oracle_790":
        len(
            oracle_ids
        )
        == 790,

    "oracle_active_737":
        len(
            active_ids
        )
        == 737,

    "oracle_deleted_49":
        len(
            deleted_ids
        )
        == 49,

    "oracle_nested_4":
        len(
            nested_ids
        )
        == 4,

    "ekb_active_missing_zero":
        len(
            ekb_class[
                "active_missing"
            ]
        )
        == 0,

    "ekb_deleted_present_32":
        len(
            ekb_class[
                "deleted_present"
            ]
        )
        == 32,

    "ekb_nested_promoted_zero":
        len(
            ekb_class[
                "nested_promoted"
            ]
        )
        == 0,
}


print()
print("=" * 120)
print("ASSERTIONS DE CONTRÔLE")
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
print("OUTPUTS")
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
        "TEST 22b : DIAGNOSTIC COMPLETE — "
        "oracle et baseline EKB cohérents. "
        "Analyser maintenant la colonne NOTEBOOK."
    )

else:

    print(
        "TEST 22b : ATTENTION — "
        "un invariant antérieur a changé."
    )

print("=" * 120)
print("FIN")
print("=" * 120)