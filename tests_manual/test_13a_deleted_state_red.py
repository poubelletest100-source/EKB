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


# =====================================================================
# TEST 1 — DELETED SIMPLE
#
# Ce comportement fonctionne déjà et sert de garde-fou.
# =====================================================================

xml = """
<p>
ACTIVE_A

<?CLG.MDFO
    ID="O1"
    IDREF="C1"
    ACTION="DELETED"
    LEVEL="STRUCTURE"
?>

DELETED_A

<?CLG.MDFC
    ID="C1"
    IDREF="O1"
?>

ACTIVE_B
</p>
"""


soup = BeautifulSoup(
    xml,
    "lxml",
)

result = str(
    xml_parser.GenericTag(
        soup.find("p")
    )
)


print()
print("=" * 100)
print("TEST 1 — DELETED SIMPLE")
print("=" * 100)

check(
    "ACTIVE_A" in result,
    "texte actif avant conservé",
)

check(
    "DELETED_A" not in result,
    "texte DELETED simple supprimé",
)

check(
    "ACTIVE_B" in result,
    "texte actif après conservé",
)


# =====================================================================
# TEST 2 — DELETED > REPLACED
#
# RED attendu actuellement.
# =====================================================================

xml = """
<p>
ACTIVE_A

<?CLG.MDFO
    ID="O1"
    IDREF="C1"
    ACTION="DELETED"
    LEVEL="STRUCTURE"
?>

DELETED_BEFORE

<?CLG.MDFO
    ID="O2"
    IDREF="C2"
    ACTION="REPLACED"
    LEVEL="STRUCTURE"
?>

SHOULD_NEVER_APPEAR_REPLACED

<?CLG.MDFC
    ID="C2"
    IDREF="O2"
?>

DELETED_AFTER

<?CLG.MDFC
    ID="C1"
    IDREF="O1"
?>

ACTIVE_B
</p>
"""


soup = BeautifulSoup(
    xml,
    "lxml",
)

result = str(
    xml_parser.GenericTag(
        soup.find("p")
    )
)


print()
print("=" * 100)
print("TEST 2 — DELETED > REPLACED")
print("=" * 100)

check(
    "ACTIVE_A" in result,
    "texte actif avant conservé",
)

check(
    "DELETED_BEFORE" not in result,
    "début du DELETED supprimé",
)

check(
    "SHOULD_NEVER_APPEAR_REPLACED"
    not in result,
    "REPLACED imbriqué reste supprimé",
)

check(
    "DELETED_AFTER" not in result,
    "suppression reste active après fermeture du REPLACED",
)

check(
    "ACTIVE_B" in result,
    "texte après fermeture du DELETED conservé",
)


# =====================================================================
# TEST 3 — DELETED > INSERTED
#
# RED attendu actuellement.
# =====================================================================

xml = """
<p>
ACTIVE_A

<?CLG.MDFO
    ID="O1"
    IDREF="C1"
    ACTION="DELETED"
    LEVEL="STRUCTURE"
?>

DELETED_BEFORE

<?CLG.MDFO
    ID="O2"
    IDREF="C2"
    ACTION="INSERTED"
    LEVEL="STRUCTURE"
?>

SHOULD_NEVER_APPEAR_INSERTED

<?CLG.MDFC
    ID="C2"
    IDREF="O2"
?>

DELETED_AFTER

<?CLG.MDFC
    ID="C1"
    IDREF="O1"
?>

ACTIVE_B
</p>
"""


soup = BeautifulSoup(
    xml,
    "lxml",
)

result = str(
    xml_parser.GenericTag(
        soup.find("p")
    )
)


print()
print("=" * 100)
print("TEST 3 — DELETED > INSERTED")
print("=" * 100)

check(
    "SHOULD_NEVER_APPEAR_INSERTED"
    not in result,
    "INSERTED imbriqué dans DELETED reste supprimé",
)

check(
    "DELETED_AFTER" not in result,
    "suppression reste active après fermeture du INSERTED",
)


# =====================================================================
# TEST 4 — ARTICLE DIRECT DANS DELETED
#
# Fonctionne déjà. Garde-fou pour Division.
# =====================================================================

xml = """
<division>

    <title>
        <ti>
            <p>ROOT</p>
        </ti>
    </title>

    <article identifier="001">
        <ti.art>Article 1</ti.art>
        <sti.art>Active</sti.art>
        <p>ACTIVE_1</p>
    </article>

    <?CLG.MDFO
        ID="O1"
        IDREF="C1"
        ACTION="DELETED"
        LEVEL="STRUCTURE"
    ?>

    <article identifier="002">
        <ti.art>Article 2</ti.art>
        <sti.art>Deleted</sti.art>
        <p>DELETED_DIRECT</p>
    </article>

    <?CLG.MDFC
        ID="C1"
        IDREF="O1"
    ?>

</division>
"""


soup = BeautifulSoup(
    xml,
    "lxml",
)

division = xml_parser.Division(
    soup.find("division")
)

dumped = division.dump()

numbers = {
    str(
        item.get(
            "metadata",
            {},
        ).get(
            "Article_number"
        )
    )
    for item in dumped
}


print()
print("=" * 100)
print("TEST 4 — ARTICLE DIRECT DANS DELETED")
print("=" * 100)

check(
    "001" in numbers,
    "article actif direct conservé",
)

check(
    "002" not in numbers,
    "article direct DELETED supprimé",
)


# =====================================================================
# TEST 5 — DIVISION DANS DELETED
#
# RED attendu actuellement.
# =====================================================================

xml = """
<division>

    <title>
        <ti>
            <p>ROOT</p>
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
            <sti.art>Must disappear</sti.art>
            <p>SHOULD_NEVER_APPEAR_DIVISION</p>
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


soup = BeautifulSoup(
    xml,
    "lxml",
)

division = xml_parser.Division(
    soup.find("division")
)

dumped = division.dump()

numbers = {
    str(
        item.get(
            "metadata",
            {},
        ).get(
            "Article_number"
        )
    )
    for item in dumped
}


print()
print("=" * 100)
print("TEST 5 — DIVISION DANS DELETED")
print("=" * 100)

check(
    "010" in numbers,
    "article actif avant conservé",
)

check(
    "011" not in numbers,
    "article d'une DIVISION DELETED supprimé",
)

check(
    "012" in numbers,
    "article actif après conservé",
)


# =====================================================================
# RESUME
# =====================================================================

print()
print("=" * 100)
print("RESUME")
print("=" * 100)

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