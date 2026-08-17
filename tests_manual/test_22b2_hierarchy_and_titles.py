from __future__ import annotations

from collections import Counter
from pathlib import Path
from unicodedata import normalize
import json
import re
import runpy

from lxml import etree


PROJECT_ROOT = Path(__file__).resolve().parents[1]

T22B_SCRIPT = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22b_xml_ekb_vs_notebook.py"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22b2"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "hierarchy_title_diagnostic.json"
)


print("=" * 120)
print("TEST 22b2 — HIERARCHIE EKB vs NOTEBOOK + DIAGNOSTIC TITRES")
print("=" * 120)


# =============================================================================
# 1. REEXECUTER T22b ET RECUPERER SES OBJETS
# =============================================================================

print()
print("Chargement de T22b...")

ctx = runpy.run_path(
    str(T22B_SCRIPT)
)


ekb_by_id = ctx[
    "ekb_by_id"
]

notebook_by_id = ctx[
    "notebook_by_id"
]

xml_path = Path(
    ctx[
        "xml_path"
    ]
)


print(
    "EKB articles :",
    len(
        ekb_by_id
    ),
)

print(
    "Notebook articles :",
    len(
        notebook_by_id
    ),
)


# =============================================================================
# 2. HELPERS
# =============================================================================

def levels(
    item,
):

    return {
        str(key):
            str(value)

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


def normalize_value(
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
        "\xa0",
        " ",
    )

    value = re.sub(
        r"\s+",
        " ",
        value,
    )

    return value.strip()


def normalized_levels(
    item,
):

    return {
        key:
            normalize_value(
                value
            )

        for key, value
        in levels(
            item
        ).items()
    }


# =============================================================================
# 3. HIERARCHIE
# =============================================================================

common_ids = sorted(
    set(
        ekb_by_id
    )
    & set(
        notebook_by_id
    )
)


exact_same = []
normalized_same = []
real_differences = []


for article_id in common_ids:

    ekb_levels = levels(
        ekb_by_id[
            article_id
        ]
    )

    nb_levels = levels(
        notebook_by_id[
            article_id
        ]
    )


    if (
        ekb_levels
        == nb_levels
    ):

        exact_same.append(
            article_id
        )

        continue


    ekb_norm = normalized_levels(
        ekb_by_id[
            article_id
        ]
    )

    nb_norm = normalized_levels(
        notebook_by_id[
            article_id
        ]
    )


    if (
        ekb_norm
        == nb_norm
    ):

        normalized_same.append(
            article_id
        )

    else:

        real_differences.append(
            {
                "article_id":
                    article_id,

                "ekb":
                    ekb_levels,

                "notebook":
                    nb_levels,

                "ekb_normalized":
                    ekb_norm,

                "notebook_normalized":
                    nb_norm,
            }
        )


print()
print("=" * 120)
print("1. HIERARCHIE")
print("=" * 120)

print(
    "Common articles :",
    len(
        common_ids
    ),
)

print(
    "Exact same :",
    len(
        exact_same
    ),
)

print(
    "Same après normalisation :",
    len(
        normalized_same
    ),
)

print(
    "Vraies différences :",
    len(
        real_differences
    ),
)


print()
print(
    "Premiers exemples :"
)


for item in (
    real_differences[:10]
):

    print()
    print(
        "-" * 120
    )

    print(
        "ARTICLE",
        item[
            "article_id"
        ],
    )

    print(
        "EKB :",
        item[
            "ekb"
        ],
    )

    print(
        "NOTEBOOK :",
        item[
            "notebook"
        ],
    )


# =============================================================================
# 4. ANALYSE DES CLES
# =============================================================================

key_patterns = Counter()


for article_id in common_ids:

    ekb_keys = tuple(
        sorted(
            levels(
                ekb_by_id[
                    article_id
                ]
            )
        )
    )

    nb_keys = tuple(
        sorted(
            levels(
                notebook_by_id[
                    article_id
                ]
            )
        )
    )


    key_patterns[
        (
            ekb_keys,
            nb_keys,
        )
    ] += 1


print()
print("=" * 120)
print("2. PATTERNS DE CLES DE NIVEAU")
print("=" * 120)


for pattern, count in (
    key_patterns
    .most_common(
        20
    )
):

    print(
        count,
        "article(s)"
    )

    print(
        "  EKB :",
        pattern[0],
    )

    print(
        "  NB  :",
        pattern[1],
    )


# =============================================================================
# 5. XML TITRES 090 / 255 / 351
# =============================================================================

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


def find_article(
    identifier,
):

    for node in tree.iter():

        if (
            local_name(
                node
            )
            == "ARTICLE"
            and str(
                node.get(
                    "IDENTIFIER"
                )
                or ""
            )
            == identifier
        ):

            return node

    return None


def direct_child(
    node,
    wanted,
):

    wanted = wanted.upper()

    for child in node:

        if (
            isinstance(
                child.tag,
                str
            )
            and local_name(
                child
            )
            == wanted
        ):

            return child

    return None


TITLE_IDS = [
    "090",
    "255",
    "351",
]


title_diagnostics = []


print()
print("=" * 120)
print("3. DIAGNOSTIC DES TROIS TITRES")
print("=" * 120)


for article_id in TITLE_IDS:

    article = find_article(
        article_id
    )


    if article is None:

        print(
            "ARTICLE INTROUVABLE :",
            article_id,
        )

        continue


    sti = direct_child(
        article,
        "STI.ART",
    )


    if sti is None:

        print(
            "STI.ART INTROUVABLE :",
            article_id,
        )

        continue


    raw_xml = etree.tostring(
        sti,
        encoding="unicode",
        with_tail=False,
    )


    iter_segments = list(
        sti.itertext()
    )


    iter_join_empty = "".join(
        iter_segments
    )


    iter_join_space = " ".join(
        segment.strip()
        for segment in iter_segments
        if segment.strip()
    )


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


    diagnostic = {
        "article_id":
            article_id,

        "raw_sti_xml":
            raw_xml,

        "itertext_segments":
            iter_segments,

        "join_empty":
            iter_join_empty,

        "join_space":
            iter_join_space,

        "ekb_title":
            ekb_title,

        "notebook_title":
            nb_title,
    }


    title_diagnostics.append(
        diagnostic
    )


    print()
    print(
        "-" * 120
    )

    print(
        "ARTICLE",
        article_id,
    )

    print(
        "RAW STI.ART :"
    )

    print(
        raw_xml
    )

    print(
        "ITER segments :",
        repr(
            iter_segments
        ),
    )

    print(
        "JOIN '' :",
        repr(
            iter_join_empty
        ),
    )

    print(
        "JOIN ' ' :",
        repr(
            iter_join_space
        ),
    )

    print(
        "EKB :",
        repr(
            ekb_title
        ),
    )

    print(
        "NB  :",
        repr(
            nb_title
        ),
    )


# =============================================================================
# 6. EST-CE QUE get_text(strip=True) EST LE FACTEUR ?
# =============================================================================

from bs4 import BeautifulSoup


soup = BeautifulSoup(
    xml_path.read_text(
        encoding="utf-8"
    ),
    "lxml",
)


bs_diagnostics = []


print()
print("=" * 120)
print("4. BEAUTIFULSOUP — strip vs separator")
print("=" * 120)


for article_id in TITLE_IDS:

    article = soup.find(
        "article",
        attrs={
            "identifier":
                article_id
        },
    )


    if article is None:

        continue


    sti = article.find(
        "sti.art",
        recursive=False,
    )


    if sti is None:

        continue


    strip_only = sti.get_text(
        strip=True
    )


    separator_space = sti.get_text(
        " ",
        strip=True,
    )


    bs_diagnostics.append(
        {
            "article_id":
                article_id,

            "get_text_strip":
                strip_only,

            "get_text_space_strip":
                separator_space,
        }
    )


    print()
    print(
        "ARTICLE",
        article_id,
    )

    print(
        "get_text(strip=True)      :",
        repr(
            strip_only
        ),
    )

    print(
        'get_text(" ", strip=True) :',
        repr(
            separator_space
        ),
    )


# =============================================================================
# 7. OUTPUT
# =============================================================================

payload = {
    "hierarchy": {
        "common":
            len(
                common_ids
            ),

        "exact_same":
            len(
                exact_same
            ),

        "normalized_same":
            len(
                normalized_same
            ),

        "real_difference_count":
            len(
                real_differences
            ),

        "real_differences_first_50":
            real_differences[
                :50
            ],
    },

    "key_patterns": [
        {
            "count":
                count,

            "ekb_keys":
                list(
                    pattern[0]
                ),

            "notebook_keys":
                list(
                    pattern[1]
                ),
        }

        for pattern, count
        in key_patterns.most_common()
    ],

    "title_diagnostics":
        title_diagnostics,

    "beautifulsoup":
        bs_diagnostics,
}


OUTPUT_JSON.write_text(
    json.dumps(
        payload,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


# =============================================================================
# 8. ASSERTIONS NON CONTROVERSÉES
# =============================================================================

checks = {
    "common_769":
        len(
            common_ids
        )
        == 769,

    "title_cases_3":
        len(
            title_diagnostics
        )
        == 3,

    "bs_title_cases_3":
        len(
            bs_diagnostics
        )
        == 3,
}


print()
print("=" * 120)
print("5. ASSERTIONS")
print("=" * 120)


for key, value in checks.items():

    print(
        key,
        "=>",
        "PASS"
        if value
        else "FAIL",
    )


print()
print(
    "Output :",
    OUTPUT_JSON,
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)