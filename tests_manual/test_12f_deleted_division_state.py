from pathlib import Path
import sys

from bs4 import BeautifulSoup


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.xml_parser as xml_parser


def parse_division(xml):

    soup = BeautifulSoup(
        xml,
        "lxml",
    )

    division_node = soup.find(
        "division"
    )

    division = xml_parser.Division(
        division_node
    )

    dumped = division.dump()

    return division, dumped


def show_case(name, xml):

    print()
    print("=" * 110)
    print(name)
    print("=" * 110)

    division, dumped = parse_division(
        xml
    )

    print()
    print("DUMP :")

    for item in dumped:

        metadata = item.get(
            "metadata",
            {}
        )

        print(
            "ARTICLE =",
            metadata.get(
                "Article_number"
            ),
        )

        print(
            "TITLE   =",
            metadata.get(
                "Article_Title"
            ),
        )

        print(
            "TEXT    =",
            repr(
                item.get(
                    "text"
                )
            ),
        )

        print()

    article_numbers = [
        str(
            item.get(
                "metadata",
                {}
            ).get(
                "Article_number"
            )
        )
        for item in dumped
    ]

    return article_numbers, dumped


print("=" * 110)
print("TEST DE SUPPRESSION AU NIVEAU DIVISION")
print("=" * 110)


# ============================================================================
# CAS 1
#
# Article directement compris dans DELETED.
#
# Le code Division possède explicitement :
#
#     article and not is_to_delete
#
# Donc ce cas devrait fonctionner.
# ============================================================================

case_1 = """
<division>

    <title>
        <ti>
            <p>ROOT DIVISION</p>
        </ti>
    </title>

    <article identifier="001">
        <ti.art>Article 1</ti.art>
        <sti.art>Active before</sti.art>
        <p>ACTIVE_BEFORE</p>
    </article>

    <?CLG.MDFO
        ID="O1"
        IDREF="C1"
        ACTION="DELETED"
        LEVEL="STRUCTURE"
    ?>

    <article identifier="002">
        <ti.art>Article 2</ti.art>
        <sti.art>Deleted direct article</sti.art>
        <p>DIRECT_DELETED_ARTICLE</p>
    </article>

    <?CLG.MDFC
        ID="C1"
        IDREF="O1"
    ?>

    <article identifier="003">
        <ti.art>Article 3</ti.art>
        <sti.art>Active after</sti.art>
        <p>ACTIVE_AFTER</p>
    </article>

</division>
"""


case_1_articles, _ = show_case(
    "CAS 1 - ARTICLE DIRECT DANS DELETED",
    case_1,
)


# ============================================================================
# CAS 2
#
# Division entière comprise dans DELETED.
#
# Le code actuel ajoute une division enfant sans tester is_to_delete.
#
# C'est le cas que nous voulons vérifier.
# ============================================================================

case_2 = """
<division>

    <title>
        <ti>
            <p>ROOT DIVISION</p>
        </ti>
    </title>

    <article identifier="010">
        <ti.art>Article 10</ti.art>
        <sti.art>Active before</sti.art>
        <p>ACTIVE_BEFORE</p>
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
                <p>DELETED CHILD DIVISION</p>
            </ti>
        </title>

        <article identifier="011">
            <ti.art>Article 11</ti.art>
            <sti.art>Should not exist</sti.art>
            <p>DELETED_DIVISION_ARTICLE</p>
        </article>

    </division>

    <?CLG.MDFC
        ID="C2"
        IDREF="O2"
    ?>

    <article identifier="012">
        <ti.art>Article 12</ti.art>
        <sti.art>Active after</sti.art>
        <p>ACTIVE_AFTER</p>
    </article>

</division>
"""


case_2_articles, case_2_dump = show_case(
    "CAS 2 - DIVISION ENTIERE DANS DELETED",
    case_2,
)


# ============================================================================
# CAS 3
#
# DELETED contenant une division puis un article direct.
#
# Permet de vérifier que la division ne modifie pas seulement le résultat
# local mais que l'état DELETED reste aussi cohérent après elle.
# ============================================================================

case_3 = """
<division>

    <title>
        <ti>
            <p>ROOT DIVISION</p>
        </ti>
    </title>

    <?CLG.MDFO
        ID="O3"
        IDREF="C3"
        ACTION="DELETED"
        LEVEL="STRUCTURE"
    ?>

    <division>

        <title>
            <ti>
                <p>DELETED CHILD DIVISION</p>
            </ti>
        </title>

        <article identifier="020">
            <ti.art>Article 20</ti.art>
            <sti.art>Deleted via division</sti.art>
            <p>SHOULD_NOT_APPEAR_A</p>
        </article>

    </division>

    <article identifier="021">
        <ti.art>Article 21</ti.art>
        <sti.art>Deleted direct</sti.art>
        <p>SHOULD_NOT_APPEAR_B</p>
    </article>

    <?CLG.MDFC
        ID="C3"
        IDREF="O3"
    ?>

    <article identifier="022">
        <ti.art>Article 22</ti.art>
        <sti.art>Active</sti.art>
        <p>SHOULD_APPEAR</p>
    </article>

</division>
"""


case_3_articles, _ = show_case(
    "CAS 3 - DIVISION + ARTICLE DANS DELETED",
    case_3,
)


# ============================================================================
# VERIFICATIONS
# ============================================================================

print()
print("=" * 110)
print("VERIFICATIONS")
print("=" * 110)


print()
print("CAS 1")
print(
    "001 actif présent       :",
    "001" in case_1_articles,
)
print(
    "002 supprimé présent    :",
    "002" in case_1_articles,
)
print(
    "003 actif présent       :",
    "003" in case_1_articles,
)


print()
print("CAS 2")
print(
    "010 actif présent       :",
    "010" in case_2_articles,
)
print(
    "011 division supprimée  :",
    "011" in case_2_articles,
)
print(
    "012 actif présent       :",
    "012" in case_2_articles,
)


print()
print("CAS 3")
print(
    "020 division supprimée  :",
    "020" in case_3_articles,
)
print(
    "021 article supprimé    :",
    "021" in case_3_articles,
)
print(
    "022 actif présent       :",
    "022" in case_3_articles,
)


print()
print("=" * 110)
print("COMPORTEMENT CORRECT ATTENDU")
print("=" * 110)

print(
    """
CAS 1 :
    001 = présent
    002 = absent
    003 = présent

CAS 2 :
    010 = présent
    011 = absent
    012 = présent

CAS 3 :
    020 = absent
    021 = absent
    022 = présent
"""
)

print("=" * 110)
print("FIN")
print("=" * 110)