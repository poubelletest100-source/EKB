from pathlib import Path
import sys
import json
import tempfile


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.chunking as chunking


DATA_PATH = (
    Path(config.DATA_PATH)
    / config.INPUTS_FOLDER
)


print("=" * 120)
print("TEST 16b — CONTRAT RUNTIME DE LA RECURSION")
print("=" * 120)


# =============================================================================
# 1. INVENTAIRE REEL DES DOSSIERS
# =============================================================================

print()
print("=" * 120)
print("DOSSIERS REELS DU CORPUS")
print("=" * 120)

print(
    "DATA_PATH :",
    DATA_PATH,
)


folders = sorted(
    p.name
    for p in DATA_PATH.iterdir()
    if p.is_dir()
)


print(
    "Nombre de dossiers :",
    len(folders),
)


for folder in folders[:100]:

    print(folder)


# =============================================================================
# 2. IDENTIFIANTS CONNUS SELON LE CODE
# =============================================================================

known_ids = (
    chunking._known_regulation_ids(
        str(DATA_PATH)
    )
)


print()
print("=" * 120)
print("_known_regulation_ids")
print("=" * 120)

print(
    "Nombre :",
    len(known_ids),
)


for value in sorted(known_ids)[:100]:

    print(value)


# =============================================================================
# 3. CONVERSION INTERNE DES TUPLES
# =============================================================================

samples = [
    ("reg", 2013, 575),
    ("dir", 2013, 36),
    ("reg", 2010, 1093),
    ("reg", 2012, 648),
    ("dir", 2014, 59),
]


print()
print("=" * 120)
print("_tuple_to_reg_id")
print("=" * 120)


for item in samples:

    generated = (
        chunking._tuple_to_reg_id(
            item
        )
    )

    print()
    print(
        "Tuple :",
        item,
    )

    print(
        "ID interne :",
        generated,
    )

    print(
        "Déjà connu exactement :",
        generated in known_ids,
    )


# =============================================================================
# 4. CAS CRR
# =============================================================================

crr_tuple = (
    "reg",
    2013,
    575,
)

crr_internal = (
    chunking._tuple_to_reg_id(
        crr_tuple
    )
)


print()
print("=" * 120)
print("IDENTITE CRR")
print("=" * 120)

print(
    "Tuple CRR :",
    crr_tuple,
)

print(
    "_tuple_to_reg_id :",
    crr_internal,
)

print(
    "Présent dans known_ids :",
    crr_internal in known_ids,
)

print(
    "Dossiers physiques ressemblant au CRR :"
)


for folder in folders:

    upper = folder.upper()

    if (
        "2013R0575" in upper
        or "2013_575" in upper
    ):

        print(
            " -",
            folder,
        )


# =============================================================================
# 5. COLLECT_ALL_REFERENCES SUR LE CORPUS REEL
# =============================================================================

real_refs = (
    chunking.collect_all_references(
        str(DATA_PATH)
    )
)


print()
print("=" * 120)
print("collect_all_references — CORPUS REEL")
print("=" * 120)

print(
    "Références :",
    len(real_refs),
)


for ref in sorted(real_refs):

    print(
        ref,
        "->",
        chunking._tuple_to_reg_id(
            ref
        ),
    )


# =============================================================================
# 6. RUN_RECURSIVE_REFERENCES REEL — GARDE ANTI-RESEAU
#
# Si le résultat de T16a est cohérent, aucune fonction réseau
# ne doit être appelée puisque collect_all_references == 0.
# =============================================================================

print()
print("=" * 120)
print("DRY RUN RECURSION SUR CORPUS REEL")
print("=" * 120)


network_calls = []


original_scrape = (
    chunking.eli_scraper.scrape_from_tuple
)

original_parse = (
    chunking.xml_parser.process_all_regulations_parallel
)


def forbidden_scrape(
    *args,
    **kwargs,
):

    network_calls.append(
        (
            args,
            kwargs,
        )
    )

    raise AssertionError(
        "APPEL RESEAU INATTENDU"
    )


def forbidden_parse(
    *args,
    **kwargs,
):

    raise AssertionError(
        "PARSING INATTENDU"
    )


try:

    chunking.eli_scraper.scrape_from_tuple = (
        forbidden_scrape
    )

    chunking.xml_parser.process_all_regulations_parallel = (
        forbidden_parse
    )


    recursive_summary = (
        chunking.run_recursive_references(
            proxies={},
            max_depth=4,
        )
    )


finally:

    chunking.eli_scraper.scrape_from_tuple = (
        original_scrape
    )

    chunking.xml_parser.process_all_regulations_parallel = (
        original_parse
    )


print()
print(
    "Résumé :",
    recursive_summary,
)

print(
    "Appels réseau interceptés :",
    len(network_calls),
)


# =============================================================================
# 7. TEST SYNTHETIQUE — CELEX EXPLICITE
# =============================================================================

print()
print("=" * 120)
print("TEST SYNTHETIQUE — CELEX EXPLICITE")
print("=" * 120)


with tempfile.TemporaryDirectory() as tmp:

    tmp_root = Path(tmp)

    source_dir = (
        tmp_root
        / "source"
        / "json"
    )

    source_dir.mkdir(
        parents=True
    )


    synthetic_json = [
        {
            "metadata": {
                "Article_number": "1",
            },
            "text": (
                "This text refers explicitly "
                "to CELEX:32013L0036 and "
                "32010R1093."
            ),
        }
    ]


    synthetic_path = (
        source_dir
        / "source.json"
    )

    synthetic_path.write_text(
        json.dumps(
            synthetic_json,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


    refs = (
        chunking.collect_all_references(
            str(tmp_root)
        )
    )


    print(
        "Références trouvées :",
        sorted(refs),
    )


    print(
        "IDs internes :",
        sorted(
            chunking._tuple_to_reg_id(
                ref
            )
            for ref in refs
        ),
    )


# =============================================================================
# 8. TEST SYNTHETIQUE — CITATIONS NATURELLES
# =============================================================================

print()
print("=" * 120)
print("TEST SYNTHETIQUE — CITATIONS NATURELLES")
print("=" * 120)


with tempfile.TemporaryDirectory() as tmp:

    tmp_root = Path(tmp)

    source_dir = (
        tmp_root
        / "source"
        / "json"
    )

    source_dir.mkdir(
        parents=True
    )


    synthetic_json = [
        {
            "metadata": {
                "Article_number": "1",
            },
            "text": (
                "This text refers to "
                "Directive 2013/36/EU and "
                "Regulation (EU) No 1093/2010."
            ),
        }
    ]


    synthetic_path = (
        source_dir
        / "source.json"
    )

    synthetic_path.write_text(
        json.dumps(
            synthetic_json,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


    refs = (
        chunking.collect_all_references(
            str(tmp_root)
        )
    )


    print(
        "Références trouvées :",
        sorted(refs),
    )


# =============================================================================
# 9. FILTRAGE D'UN DOCUMENT DEJA CONNU
# =============================================================================

print()
print("=" * 120)
print("TEST SYNTHETIQUE — FILTRAGE PAR NOM DE DOSSIER")
print("=" * 120)


ref = (
    "dir",
    2013,
    36,
)

expected_folder = (
    chunking._tuple_to_reg_id(
        ref
    )
)


with tempfile.TemporaryDirectory() as tmp:

    tmp_root = Path(tmp)


    # -------------------------------------------------------------------------
    # Cas A : dossier exactement au format attendu par chunking
    # -------------------------------------------------------------------------

    (
        tmp_root
        / expected_folder
    ).mkdir()


    known = (
        chunking._known_regulation_ids(
            str(tmp_root)
        )
    )


    print(
        "Nom attendu :",
        expected_folder,
    )

    print(
        "Cas A — exact connu :",
        expected_folder in known,
    )


with tempfile.TemporaryDirectory() as tmp:

    tmp_root = Path(tmp)


    # -------------------------------------------------------------------------
    # Cas B : forme CELEX consolidée, comme le dossier CRR audité
    # -------------------------------------------------------------------------

    consolidated_name = (
        "02013L0036-20260101"
    )


    (
        tmp_root
        / consolidated_name
    ).mkdir()


    known = (
        chunking._known_regulation_ids(
            str(tmp_root)
        )
    )


    print()
    print(
        "Cas B — dossier consolidé :",
        consolidated_name,
    )

    print(
        "ID recherché par chunking :",
        expected_folder,
    )

    print(
        "Considéré déjà connu :",
        expected_folder in known,
    )


# =============================================================================
# RESUME
# =============================================================================

print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "Références réelles collectées :",
    len(real_refs),
)

print(
    "Appels réseau dry-run :",
    len(network_calls),
)

print(
    "CRR reconnu par _tuple_to_reg_id "
    "dans les dossiers actuels :",
    crr_internal in known_ids,
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)