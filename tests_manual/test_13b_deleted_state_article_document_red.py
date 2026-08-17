from pathlib import Path
import sys

from bs4 import BeautifulSoup


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.xml_parser as xml_parser


failures = []


def check(condition, message):

    if condition:
        print("PASS :", message)
    else:
        print("FAIL :", message)
        failures.append(message)


def get_article_text(xml):

    soup = BeautifulSoup(
        xml,
        "lxml",
    )

    article = xml_parser.Article(
        soup.find("article")
    )

    return str(article)


print("=" * 110)
print("TESTS RED COMPLEMENTAIRES — ARTICLE / REGDOCUMENT")
print("=" * 110)


# =====================================================================
# TEST 1 — ARTICLE : DELETED SIMPLE
# garde-fou déjà fonctionnel
# =====================================================================

xml = """
<article identifier="001">

    <ti.art>Article 1</ti.art>
    <sti.art>Test</sti.art>

    <p>ACTIVE_BEFORE</p>

    <?CLG.MDFO
        ID="O1"
        IDREF="C1"
        ACTION="DELETED"
        LEVEL="STRUCTURE"
    ?>

    <p>DELETED_SIMPLE</p>

    <?CLG.MDFC
        ID="C1"
        IDREF="O1"
    ?>

    <p>ACTIVE_AFTER</p>

</article>
"""


result = get_article_text(
    xml
)


print()
print("=" * 110)
print("TEST 1 — ARTICLE / DELETED SIMPLE")
print("=" * 110)

check(
    "ACTIVE_BEFORE" in result,
    "Article conserve le texte actif avant",
)

check(
    "DELETED_SIMPLE" not in result,
    "Article supprime un DELETED simple",
)

check(
    "ACTIVE_AFTER" in result,
    "Article conserve le texte actif après",
)


# =====================================================================
# TEST 2 — ARTICLE : DELETED > REPLACED
# doit être RED aujourd'hui
# =====================================================================

xml = """
<article identifier="002">

    <ti.art>Article 2</ti.art>
    <sti.art>Test nested replaced</sti.art>

    <p>ACTIVE_BEFORE</p>

    <?CLG.MDFO
        ID="O1"
        IDREF="C1"
        ACTION="DELETED"
        LEVEL="STRUCTURE"
    ?>

    <p>DELETED_BEFORE</p>

    <?CLG.MDFO
        ID="O2"
        IDREF="C2"
        ACTION="REPLACED"
        LEVEL="STRUCTURE"
    ?>

    <p>LEAK_REPLACED_ARTICLE</p>

    <?CLG.MDFC
        ID="C2"
        IDREF="O2"
    ?>

    <p>DELETED_AFTER</p>

    <?CLG.MDFC
        ID="C1"
        IDREF="O1"
    ?>

    <p>ACTIVE_AFTER</p>

</article>
"""


result = get_article_text(
    xml
)


print()
print("=" * 110)
print("TEST 2 — ARTICLE / DELETED > REPLACED")
print("=" * 110)

check(
    "ACTIVE_BEFORE" in result,
    "Article conserve actif avant",
)

check(
    "DELETED_BEFORE" not in result,
    "Article supprime début DELETED",
)

check(
    "LEAK_REPLACED_ARTICLE" not in result,
    "Article ne réactive pas REPLACED dans DELETED",
)

check(
    "DELETED_AFTER" not in result,
    "Article reste supprimé après fermeture REPLACED",
)

check(
    "ACTIVE_AFTER" in result,
    "Article reprend après fermeture DELETED",
)


# =====================================================================
# TEST 3 — ARTICLE : PI PAGE DANS DELETED
#
# Important :
# le code actuel considère toute ProcessingInstruction et remplace
# is_to_delete par le résultat du test ACTION="DELETED".
#
# Une PI PAGE risque donc de remettre False.
# =====================================================================

xml = """
<article identifier="003">

    <ti.art>Article 3</ti.art>
    <sti.art>Test PAGE</sti.art>

    <p>ACTIVE_BEFORE</p>

    <?CLG.MDFO
        ID="O1"
        IDREF="C1"
        ACTION="DELETED"
        LEVEL="STRUCTURE"
    ?>

    <p>DELETED_BEFORE_PAGE</p>

    <?PAGE NO="123"?>

    <p>LEAK_AFTER_PAGE</p>

    <?CLG.MDFC
        ID="C1"
        IDREF="O1"
    ?>

    <p>ACTIVE_AFTER</p>

</article>
"""


result = get_article_text(
    xml
)


print()
print("=" * 110)
print("TEST 3 — ARTICLE / PAGE DANS DELETED")
print("=" * 110)

check(
    "DELETED_BEFORE_PAGE" not in result,
    "texte avant PAGE supprimé",
)

check(
    "LEAK_AFTER_PAGE" not in result,
    "PI PAGE ne doit pas désactiver DELETED",
)

check(
    "ACTIVE_AFTER" in result,
    "texte actif après fermeture conservé",
)


# =====================================================================
# TEST 4 — REGDOCUMENT : ARTICLE DIRECT DANS DELETED
#
# RegDocument ne gère actuellement aucune PI dans ENACTING.TERMS.
# =====================================================================

xml = """
<cons.act>

    <title>
        <p>TEST DOCUMENT</p>
    </title>

    <no.celex>32000R0001</no.celex>
    <no.oj>1</no.oj>

    <enacting.terms>

        <article identifier="010">
            <ti.art>Article 10</ti.art>
            <sti.art>Active before</sti.art>
            <p>ACTIVE_10</p>
        </article>

        <?CLG.MDFO
            ID="O1"
            IDREF="C1"
            ACTION="DELETED"
            LEVEL="STRUCTURE"
        ?>

        <article identifier="011">
            <ti.art>Article 11</ti.art>
            <sti.art>Deleted at document level</sti.art>
            <p>DELETED_DOCUMENT_ARTICLE</p>
        </article>

        <?CLG.MDFC
            ID="C1"
            IDREF="O1"
        ?>

        <article identifier="012">
            <ti.art>Article 12</ti.art>
            <sti.art>Active after</sti.art>
            <p>ACTIVE_12</p>
        </article>

    </enacting.terms>

</cons.act>
"""


soup = BeautifulSoup(
    xml,
    "lxml",
)

document = xml_parser.RegDocument(
    soup.find("cons.act")
)

dumped = document.dump()

numbers = {
    str(
        item.get(
            "metadata",
            {}
        ).get(
            "Article_number"
        )
    )
    for item in dumped
}


print()
print("=" * 110)
print("TEST 4 — REGDOCUMENT / ARTICLE DIRECT DANS DELETED")
print("=" * 110)

check(
    "010" in numbers,
    "RegDocument conserve article actif avant",
)

check(
    "011" not in numbers,
    "RegDocument filtre article DELETED",
)

check(
    "012" in numbers,
    "RegDocument conserve article actif après",
)


# =====================================================================
# TEST 5 — REGDOCUMENT : DIVISION DANS DELETED
# =====================================================================

xml = """
<cons.act>

    <title>
        <p>TEST DOCUMENT</p>
    </title>

    <no.celex>32000R0001</no.celex>
    <no.oj>1</no.oj>

    <enacting.terms>

        <article identifier="020">
            <ti.art>Article 20</ti.art>
            <sti.art>Active</sti.art>
            <p>ACTIVE_20</p>
        </article>

        <?CLG.MDFO
            ID="O2"
            IDREF="C2"
            ACTION="DELETED"
            LEVEL="STRUCTURE"
        ?>

        <division>

            <title>
                <ti>
                    <p>DELETED DIVISION</p>
                </ti>
            </title>

            <article identifier="021">
                <ti.art>Article 21</ti.art>
                <sti.art>Deleted via document division</sti.art>
                <p>DELETED_DOCUMENT_DIVISION</p>
            </article>

        </division>

        <?CLG.MDFC
            ID="C2"
            IDREF="O2"
        ?>

        <article identifier="022">
            <ti.art>Article 22</ti.art>
            <sti.art>Active after</sti.art>
            <p>ACTIVE_22</p>
        </article>

    </enacting.terms>

</cons.act>
"""


soup = BeautifulSoup(
    xml,
    "lxml",
)

document = xml_parser.RegDocument(
    soup.find("cons.act")
)

dumped = document.dump()

numbers = {
    str(
        item.get(
            "metadata",
            {}
        ).get(
            "Article_number"
        )
    )
    for item in dumped
}


print()
print("=" * 110)
print("TEST 5 — REGDOCUMENT / DIVISION DANS DELETED")
print("=" * 110)

check(
    "020" in numbers,
    "RegDocument conserve article actif avant division",
)

check(
    "021" not in numbers,
    "RegDocument filtre DIVISION DELETED",
)

check(
    "022" in numbers,
    "RegDocument conserve article actif après division",
)


# =====================================================================
# RESUME
# =====================================================================

print()
print("=" * 110)
print("RESUME")
print("=" * 110)

print(
    "Nombre d'échecs :",
    len(failures),
)


if failures:

    print()

    for failure in failures:

        print(
            " -",
            failure,
        )

    print()
    print(
        "STATUT GLOBAL : RED — comportement actuel non conforme"
    )

    sys.exit(1)


print(
    "STATUT GLOBAL : GREEN"
)