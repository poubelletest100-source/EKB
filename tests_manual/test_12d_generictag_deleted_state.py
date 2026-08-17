from pathlib import Path
import sys

from bs4 import BeautifulSoup, ProcessingInstruction


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import modules.xml_parser as xml_parser


def run_case(name, xml):

    soup = BeautifulSoup(
        xml,
        "lxml",
    )

    node = soup.find("p")

    print()
    print("=" * 100)
    print(name)
    print("=" * 100)

    print()
    print("CONTENU BEAUTIFULSOUP :")

    for i, child in enumerate(
        node.contents,
        start=1,
    ):

        print(
            i,
            type(child).__name__,
            repr(str(child)),
        )

        if isinstance(
            child,
            ProcessingInstruction,
        ):

            print(
                "   PI =",
                str(child),
            )

    parsed = xml_parser.GenericTag(
        node
    )

    result = str(
        parsed
    )

    print()
    print("RESULTAT GENERICTAG :")
    print(
        repr(result)
    )

    return result


print("=" * 100)
print("TEST UNITAIRE DE L'ETAT DELETED DANS GENERICTAG")
print("=" * 100)


# ============================================================================
# CAS 1
#
# DELETED simple :
# comportement actuel attendu = correct.
# ============================================================================

case_1 = """
<p>
ACTIVE_A
<?CLG.MDFO ID="O1" IDREF="C1"
ACTION="DELETED" LEVEL="STRUCTURE"?>
DELETED_A
<?CLG.MDFC ID="C1" IDREF="O1"?>
ACTIVE_B
</p>
"""


result_1 = run_case(
    "CAS 1 - DELETED SIMPLE",
    case_1,
)


# ============================================================================
# CAS 2
#
# DELETED contenant REPLACED.
#
# Juridiquement / structurellement :
# tout ce qui se trouve dans le DELETED parent doit rester supprimé.
#
# Le code actuel devrait réactiver le texte au REPLACED.
# ============================================================================

case_2 = """
<p>
ACTIVE_A
<?CLG.MDFO ID="O1" IDREF="C1"
ACTION="DELETED" LEVEL="STRUCTURE"?>

DELETED_BEFORE

<?CLG.MDFO ID="O2" IDREF="C2"
ACTION="REPLACED" LEVEL="STRUCTURE"?>

LEAK_REPLACED

<?CLG.MDFC ID="C2" IDREF="O2"?>

DELETED_AFTER

<?CLG.MDFC ID="C1" IDREF="O1"?>

ACTIVE_B
</p>
"""


result_2 = run_case(
    "CAS 2 - DELETED > REPLACED",
    case_2,
)


# ============================================================================
# CAS 3
#
# Même contrôle avec INSERTED.
# ============================================================================

case_3 = """
<p>
ACTIVE_A
<?CLG.MDFO ID="O1" IDREF="C1"
ACTION="DELETED" LEVEL="STRUCTURE"?>

DELETED_BEFORE

<?CLG.MDFO ID="O2" IDREF="C2"
ACTION="INSERTED" LEVEL="STRUCTURE"?>

LEAK_INSERTED

<?CLG.MDFC ID="C2" IDREF="O2"?>

DELETED_AFTER

<?CLG.MDFC ID="C1" IDREF="O1"?>

ACTIVE_B
</p>
"""


result_3 = run_case(
    "CAS 3 - DELETED > INSERTED",
    case_3,
)


# ============================================================================
# VERIFICATIONS
# ============================================================================

print()
print("=" * 100)
print("VERIFICATIONS")
print("=" * 100)


def contains(result, value):

    return value in result


print()
print("CAS 1")
print(
    " ACTIVE_A présent       :",
    contains(
        result_1,
        "ACTIVE_A",
    ),
)

print(
    " DELETED_A présent      :",
    contains(
        result_1,
        "DELETED_A",
    ),
)

print(
    " ACTIVE_B présent       :",
    contains(
        result_1,
        "ACTIVE_B",
    ),
)


print()
print("CAS 2")

print(
    " DELETED_BEFORE présent :",
    contains(
        result_2,
        "DELETED_BEFORE",
    ),
)

print(
    " LEAK_REPLACED présent  :",
    contains(
        result_2,
        "LEAK_REPLACED",
    ),
)

print(
    " DELETED_AFTER présent  :",
    contains(
        result_2,
        "DELETED_AFTER",
    ),
)


print()
print("CAS 3")

print(
    " DELETED_BEFORE présent :",
    contains(
        result_3,
        "DELETED_BEFORE",
    ),
)

print(
    " LEAK_INSERTED présent  :",
    contains(
        result_3,
        "LEAK_INSERTED",
    ),
)

print(
    " DELETED_AFTER présent  :",
    contains(
        result_3,
        "DELETED_AFTER",
    ),
)


print()
print("=" * 100)
print("COMPORTEMENT CORRECT ATTENDU")
print("=" * 100)

print(
    """
CAS 1 :
    ACTIVE_A   = présent
    DELETED_A  = absent
    ACTIVE_B   = présent

CAS 2 :
    ACTIVE_A        = présent
    DELETED_BEFORE  = absent
    LEAK_REPLACED   = absent
    DELETED_AFTER   = absent
    ACTIVE_B        = présent

CAS 3 :
    ACTIVE_A        = présent
    DELETED_BEFORE  = absent
    LEAK_INSERTED   = absent
    DELETED_AFTER   = absent
    ACTIVE_B        = présent
"""
)

print("=" * 100)
print("FIN")
print("=" * 100)