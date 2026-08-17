from __future__ import annotations

from pathlib import Path
import hashlib
import inspect
import json
import sys

from bs4 import BeautifulSoup


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from modules import xml_parser


EXPECTED_XML = "CL2013R0575EN0210010.0001.xml"

OUTPUT_DIR = (
    PROJECT_ROOT
    / "tests_manual"
    / "test_22b3"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "runtime_parser_diagnostic.json"
)


print("=" * 120)
print("TEST 22b3 — SOURCE RUNTIME XML_PARSER + CAUSE DES CONCATENATIONS")
print("=" * 120)


# =============================================================================
# 1. MODULE RUNTIME
# =============================================================================

module_path = Path(
    inspect.getfile(
        xml_parser
    )
).resolve()


source_text = module_path.read_text(
    encoding="utf-8",
    errors="replace",
)


source_sha = hashlib.sha256(
    source_text.encode(
        "utf-8"
    )
).hexdigest()


print()
print("=" * 120)
print("1. MODULE RUNTIME")
print("=" * 120)

print(
    "xml_parser module :",
    module_path,
)

print(
    "SHA256 :",
    source_sha,
)


# =============================================================================
# 2. SOURCE EXACT DES CLASSES
# =============================================================================

classes = {
    "GenericTag":
        xml_parser.GenericTag,

    "Article":
        xml_parser.Article,

    "Division":
        xml_parser.Division,

    "RegDocument":
        xml_parser.RegDocument,
}


class_sources = {}


print()
print("=" * 120)
print("2. SOURCE RUNTIME EXACT")
print("=" * 120)


for name, cls in classes.items():

    src = inspect.getsource(
        cls
    )

    class_sources[
        name
    ] = src

    print()
    print("-" * 120)
    print(name)
    print("-" * 120)

    print(
        src
    )


# =============================================================================
# 3. XML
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


xml_content = xml_path.read_text(
    encoding="utf-8"
)


print()
print("=" * 120)
print("3. XML")
print("=" * 120)

print(
    "XML :",
    xml_path,
)


# =============================================================================
# 4. BEAUTIFULSOUP — MEME MODE QUE LE RUNTIME
# =============================================================================

soup = BeautifulSoup(
    xml_content,
    "lxml",
)


# =============================================================================
# 5. PREMIERE DIVISION : PART ONE
# =============================================================================

first_division = soup.find(
    "division"
)


if first_division is None:

    raise RuntimeError(
        "Aucune DIVISION"
    )


title_tag = first_division.find(
    "title",
    recursive=False,
)


if title_tag is None:

    raise RuntimeError(
        "TITLE absent"
    )


ti = title_tag.find(
    "ti",
    recursive=False,
)

sti = title_tag.find(
    "sti",
    recursive=False,
)


ti_p = (
    ti.find(
        "p",
        recursive=False,
    )
    if ti
    else None
)


sti_p = (
    sti.find(
        "p",
        recursive=False,
    )
    if sti
    else None
)


division_diag = {
    "raw_title":
        str(
            title_tag
        ),

    "title_get_text_strip":
        title_tag.get_text(
            strip=True
        ),

    "title_get_text_no_strip":
        title_tag.get_text(),

    "title_get_text_space_strip":
        title_tag.get_text(
            " ",
            strip=True,
        ),

    "ti_p_strip":
        (
            ti_p.get_text(
                strip=True
            )
            if ti_p
            else None
        ),

    "ti_p_no_strip":
        (
            ti_p.get_text()
            if ti_p
            else None
        ),

    "sti_p_strip":
        (
            sti_p.get_text(
                strip=True
            )
            if sti_p
            else None
        ),

    "sti_p_no_strip":
        (
            sti_p.get_text()
            if sti_p
            else None
        ),
}


print()
print("=" * 120)
print("4. PREMIERE DIVISION")
print("=" * 120)


for key, value in (
    division_diag.items()
):

    print(
        key,
        "=",
        repr(
            value
        ),
    )


# =============================================================================
# 6. CE QUE PRODUIT DIRECTEMENT LA CLASSE RUNTIME
# =============================================================================

runtime_division = (
    xml_parser.Division(
        first_division
    )
)


runtime_division_diag = {
    "title":
        runtime_division.title,

    "subtitle":
        runtime_division.subtitle,

    "dump_title":
        (
            runtime_division.title
            + " : "
            + runtime_division.subtitle
        ),
}


print()
print("=" * 120)
print("5. DIVISION RUNTIME")
print("=" * 120)


for key, value in (
    runtime_division_diag.items()
):

    print(
        key,
        "=",
        repr(
            value
        ),
    )


# =============================================================================
# 7. ARTICLES 090 / 255 / 351
# =============================================================================

ARTICLE_IDS = [
    "090",
    "255",
    "351",
]


article_diags = []


print()
print("=" * 120)
print("6. TITRES ARTICLES — MODES BEAUTIFULSOUP")
print("=" * 120)


for article_id in ARTICLE_IDS:

    article = soup.find(
        "article",
        attrs={
            "identifier":
                article_id
        },
    )


    if article is None:

        continue


    sti_art = article.find(
        "sti.art",
        recursive=False,
    )


    if sti_art is None:

        continue


    runtime_article = (
        xml_parser.Article(
            article
        )
    )


    diag = {
        "article":
            article_id,

        "raw":
            str(
                sti_art
            ),

        "get_text_strip":
            sti_art.get_text(
                strip=True
            ),

        "get_text_no_strip":
            sti_art.get_text(),

        "get_text_space_strip":
            sti_art.get_text(
                " ",
                strip=True,
            ),

        "runtime_subtitle":
            runtime_article.subtitle,
    }


    article_diags.append(
        diag
    )


    print()
    print(
        "ARTICLE",
        article_id,
    )


    for key, value in (
        diag.items()
    ):

        if key == "article":
            continue

        print(
            " ",
            key,
            "=",
            repr(
                value
            ),
        )


# =============================================================================
# 8. TEST IMPORTANT : get_text() SANS strip
# =============================================================================

expected_no_strip = {
    "090":
        "Alternative to 1250 % risk weight",

    "255":
        "Determination of KIRB and KSA",

    "351":
        "De minimis and weighting for foreign exchange risk",
}


no_strip_checks = {}


for diag in article_diags:

    article_id = (
        diag[
            "article"
        ]
    )

    no_strip_checks[
        article_id
    ] = (
        diag[
            "get_text_no_strip"
        ]
        == expected_no_strip[
            article_id
        ]
    )


print()
print("=" * 120)
print("7. get_text() SANS strip")
print("=" * 120)


for article_id, ok in (
    no_strip_checks.items()
):

    print(
        article_id,
        "=>",
        "PASS"
        if ok
        else "FAIL",
    )


# =============================================================================
# 9. SOURCE SIGNATURES
# =============================================================================

division_source = (
    class_sources[
        "Division"
    ]
)


article_source = (
    class_sources[
        "Article"
    ]
)


source_flags = {
    "division_uses_ti_p":
        "tag.ti.p" in division_source,

    "division_uses_tag_get_text":
        "tag.get_text" in division_source,

    "article_uses_strip_true":
        "get_text(strip=True)"
        in article_source,

    "division_uses_strip_true":
        "get_text(strip=True)"
        in division_source,
}


print()
print("=" * 120)
print("8. SIGNATURES SOURCE")
print("=" * 120)


for key, value in (
    source_flags.items()
):

    print(
        key,
        "=>",
        value,
    )


# =============================================================================
# 10. OUTPUT
# =============================================================================

payload = {
    "module": {
        "path":
            str(
                module_path
            ),

        "sha256":
            source_sha,
    },

    "class_sources":
        class_sources,

    "division":
        division_diag,

    "runtime_division":
        runtime_division_diag,

    "articles":
        article_diags,

    "no_strip_checks":
        no_strip_checks,

    "source_flags":
        source_flags,
}


OUTPUT_JSON.write_text(
    json.dumps(
        payload,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


print()
print("=" * 120)
print("9. OUTPUT")
print("=" * 120)

print(
    OUTPUT_JSON
)


print()
print("=" * 120)
print("FIN")
print("=" * 120)